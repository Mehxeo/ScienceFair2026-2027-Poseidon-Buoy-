"""Experiment 3: reactive (bidirectional) PTO control through an H-bridge.
PTO torque on hinge 1: tau = -(c*w1 + k*th1), clipped by current limit.
Electrical power at the motor terminals P_e = tau_abs*w1 - I^2 Rw (I = |tau|/Ke);
bus power = eta*P_e if P_e>0 else P_e/eta  (losses both directions).
k < 0 softens the pendulum (lowers resonance), k > 0 stiffens it."""
import json, numpy as np
from numba import njit
from multiprocessing import Pool
from sim import default_params, simulate, G
from experiments import draw_sequence, DT, paired_boot, z3, zb, zg, zo, FPS, SXS
from sim import make_excitation

P0, PD = default_params()
ETA = 0.85       # converter efficiency each direction (placeholder)
IMAX = 0.6       # A current limit
P_AUX_R = 0.3e-3 # W: MCU + current loop + encoder sensing (placeholder)


@njit(cache=True)
def deriv_r(y, a_b, c, k, p, imax, out):
    th1, th2, w1, w2 = y[0], y[1], y[2], y[3]
    m1, m2, l1, l2, J1 = p[0], p[1], p[2], p[3], p[4]
    c1, c2, tauc, epsw, Ke = p[5], p[6], p[7], p[8], p[9]
    tau = -(c * w1 + k * th1)
    tmax = Ke * imax
    if tau > tmax: tau = tmax
    if tau < -tmax: tau = -tmax
    tau_f1 = c1 * w1 + tauc * np.tanh(w1 / epsw)
    tau_f2 = c2 * (w2 - w1)
    d = th1 - th2
    cd, sd = np.cos(d), np.sin(d)
    M11 = (m1 + m2) * l1 * l1 + J1; M12 = m2 * l1 * l2 * cd; M22 = m2 * l2 * l2
    f1 = (-m2 * l1 * l2 * sd * w2 * w2 - (m1 + m2) * G * l1 * np.sin(th1)
          - (m1 + m2) * l1 * np.cos(th1) * a_b - tau_f1 + tau_f2 + tau)
    f2 = (m2 * l1 * l2 * sd * w1 * w1 - m2 * G * l2 * np.sin(th2)
          - m2 * l2 * np.cos(th2) * a_b - tau_f2)
    det = M11 * M22 - M12 * M12
    out[0] = w1; out[1] = w2
    out[2] = (M22 * f1 - M12 * f2) / det
    out[3] = (-M12 * f1 + M11 * f2) / det
    return tau


@njit(cache=True)
def bus_power(y, c, k, p, imax, eta):
    tau = -(c * y[2] + k * y[0])
    tmax = p[9] * imax
    if tau > tmax: tau = tmax
    if tau < -tmax: tau = -tmax
    I = abs(tau) / p[9]
    Pe = -tau * y[2] - I * I * p[10]
    return eta * Pe if Pe > 0 else Pe / eta


@njit(cache=True)
def sim_r(p, acc, dt, csched, ksched, ctrl_every, imax, eta):
    n = (acc.shape[0] - 1) // 2
    y = np.zeros(4); k1 = np.zeros(4); k2 = np.zeros(4); k3 = np.zeros(4); k4 = np.zeros(4)
    tmp = np.zeros(4); E = 0.0; maxth = 0.0
    for i in range(n):
        j = min(i // ctrl_every, csched.shape[0] - 1)
        c = csched[j]; k = ksched[j]
        P1 = bus_power(y, c, k, p, imax, eta)
        deriv_r(y, acc[2*i], c, k, p, imax, k1)
        for q in range(4): tmp[q] = y[q] + 0.5*dt*k1[q]
        deriv_r(tmp, acc[2*i+1], c, k, p, imax, k2)
        for q in range(4): tmp[q] = y[q] + 0.5*dt*k2[q]
        deriv_r(tmp, acc[2*i+1], c, k, p, imax, k3)
        for q in range(4): tmp[q] = y[q] + dt*k3[q]
        deriv_r(tmp, acc[2*i+2], c, k, p, imax, k4)
        for q in range(4): y[q] += dt/6.0*(k1[q]+2*k2[q]+2*k3[q]+k4[q])
        P2 = bus_power(y, c, k, p, imax, eta)
        E += 0.5*(P1+P2)*dt
        if abs(y[0]) > maxth: maxth = abs(y[0])
    return E, maxth


CS = np.array([0.01, 0.02, 0.04, 0.08])
KS = np.array([-0.8, -0.6, -0.4, -0.2, 0.0, 0.3])


def cell_job(args):
    ci, fp, sx, pvec = args
    rng = np.random.default_rng(7000 + 97 * ci + 11)
    acc, disp, t = make_excitation(rng, 120.0, DT, [(fp, sx)])
    out = np.zeros((len(CS), len(KS)))
    for a, c in enumerate(CS):
        for b, k in enumerate(KS):
            out[a, b] = sim_r(pvec, acc, DT, np.array([c]), np.array([k]), 10**9, IMAX, ETA)[0]
    e16, *_ = simulate(pvec, acc, DT, np.array([16.0]), 0, 0, np.zeros(3), z3, zb, zg, zo,
                       0.5, 4.0, np.zeros(4), 0.0, 0.0, 1000)
    return ci, out, e16


def seq_job(args):
    seed, cfix, kfix, table_ck, cells, pvec = args
    segs, acc, disp = draw_sequence(seed)
    e16, *_ = simulate(pvec, acc, DT, np.array([16.0]), 0, 0, np.zeros(3), z3, zb, zg, zo,
                       0.5, 4.0, np.zeros(4), 0.0, 0.0, 1000)
    efix, mth = sim_r(pvec, acc, DT, np.array([cfix]), np.array([kfix]), 10**9, IMAX, ETA)
    # oracle schedule: best (c,k) of the nearest stationary cell for each segment
    nseg = len(segs); per = int(round(300.0 / nseg / 0.5)); ce = int(round(0.5 / DT))
    cs = np.zeros(nseg * per); ks = np.zeros(nseg * per)
    for s, (fp, sx) in enumerate(segs):
        d = ((cells[:, 0] - fp) / 0.1) ** 2 + (np.log(cells[:, 1] / sx) / 0.35) ** 2
        c_, k_ = table_ck[np.argmin(d)]
        cs[s*per:(s+1)*per] = c_; ks[s*per:(s+1)*per] = k_
    eor, mth2 = sim_r(pvec, acc, DT, cs, ks, ce, IMAX, ETA)
    T = 300.0
    return dict(e16=e16, efix=efix - P_AUX_R*T, eor=eor - P_AUX_R*T, maxth=max(mth, mth2))


if __name__ == "__main__":
    cells = np.array([(fp, sx) for fp in FPS for sx in SXS])
    with Pool(2) as pool:
        out = pool.map(cell_job, [(ci, fp, sx, P0) for ci, (fp, sx) in enumerate(cells)])
    out.sort(key=lambda r: r[0])
    grid = np.array([o[1] for o in out]); e16 = np.array([o[2] for o in out])
    best_ck = []
    cellmap = []
    for ci in range(len(cells)):
        a, b = np.unravel_index(np.argmax(grid[ci]), grid[ci].shape)
        best_ck.append((CS[a], KS[b]))
        cellmap.append(dict(fp=float(cells[ci, 0]), sx=float(cells[ci, 1]), c=float(CS[a]), k=float(KS[b]),
                            gain_vs_R16_pct=float((grid[ci, a, b] / max(e16[ci], 1e-9) - 1) * 100),
                            P_R16_mW=float(e16[ci] / 120 * 1e3), P_reac_mW=float(grid[ci, a, b] / 120 * 1e3)))
    best_ck = np.array(best_ck)
    # pick one fixed (c,k) maximizing total stationary energy (dev choice)
    tot = grid.sum(axis=0); a, b = np.unravel_index(np.argmax(tot), tot.shape)
    cfix, kfix = CS[a], KS[b]
    print("fixed reactive choice c,k =", cfix, kfix)
    with Pool(2) as pool:
        res = pool.map(seq_job, [(s, cfix, kfix, best_ck, cells, P0) for s in range(5000, 5060)])
    e16s = np.array([r["e16"] for r in res]); ef = np.array([r["efix"] for r in res]); eo = np.array([r["eor"] for r in res])
    summ = dict(cfix=float(cfix), kfix=float(kfix), eta=ETA, imax=IMAX, p_aux_mW=P_AUX_R*1e3,
                R16_mean_mW=float(e16s.mean()/300*1e3),
                fixed_reactive=dict(rel_pct=float((ef-e16s).mean()/e16s.mean()*100), ci_J=paired_boot(ef-e16s),
                                    frac_improved=float((ef > e16s).mean())),
                scheduled_reactive_oracle=dict(rel_pct=float((eo-e16s).mean()/e16s.mean()*100), ci_J=paired_boot(eo-e16s),
                                               frac_improved=float((eo > e16s).mean())),
                max_theta1_rad=float(max(r["maxth"] for r in res)), cellmap=cellmap)
    # sensitivity to converter efficiency
    json.dump(summ, open("results/reactive.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k != "cellmap"}, indent=1))
    for c in cellmap:
        print("fp %.2f sx %.4f  c %.2f k %+.1f  gain %+.1f%%  (%.2f -> %.2f mW)" % (c["fp"], c["sx"], c["c"], c["k"], c["gain_vs_R16_pct"], c["P_R16_mW"], c["P_reac_mW"]))
