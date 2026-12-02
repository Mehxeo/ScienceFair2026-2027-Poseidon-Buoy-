"""Physics and numerics verification suite (maps to T01-T13 in the blueprint)."""
import numpy as np
from scipy.integrate import solve_ivp
from sim import (default_params, simulate, rk4_step, mech_energy, deriv,
                 gen_current, make_excitation, G)

p, pd = default_params()
dummy_tf = np.zeros((1, 1, 2)); dummy_tb = np.zeros(1, np.int64)
dummy_tg = np.zeros((1, 1)); dummy_or = np.zeros(1, np.int64)
results = {}


def run_fixed(pp, acc, dt, R, y0, ctrl_dt=0.5, log_every=1000):
    bank = np.array([R])
    return simulate(pp, acc, dt, bank, 0, 0, np.zeros(3), dummy_tf, dummy_tb,
                    dummy_tg, dummy_or, ctrl_dt, 4.0, y0, 0.0, 0.0, log_every)


# T01 zero input, at rest -> no motion, no power
dt = 1e-3
acc = np.zeros(2 * 20000 + 1)
E, Ea, ns, log = run_fixed(p, acc, dt, 10.0, np.zeros(4))
results["T01 zero input -> zero energy"] = (E == 0.0 and np.abs(log[:, 1]).max() == 0.0, E)

# T_cons: conservative system (no friction, open circuit) conserves energy
pc = p.copy()
for k in ("c1", "c2", "tauc"):
    pc[["m1", "m2", "l1", "l2", "J1", "c1", "c2", "tauc"].index(k)] = 0.0
y = np.array([1.2, -0.8, 0.0, 0.0])
E0 = mech_energy(y, pc)
k1 = np.zeros(4); k2 = np.zeros(4); k3 = np.zeros(4); k4 = np.zeros(4); tmp = np.zeros(4)
drift = 0.0
for n in range(60000):  # 60 s chaotic free motion
    rk4_step(y, 0.0, 0.0, 0.0, 1e12, pc, 1e-3, k1, k2, k3, k4, tmp)
    if n % 100 == 0:
        drift = max(drift, abs(mech_energy(y, pc) - E0))
scale = (pd["m1"] + pd["m2"]) * G * pd["l1"]
results["T_cons energy drift / mgl < 1e-6 (60 s chaotic)"] = (drift / scale < 1e-6, drift / scale)

# T02 passivity: fixed base, displaced, with load -> electrical energy < initial mech energy
y0 = np.array([1.0, 0.5, 0.0, 0.0])
Emech0 = mech_energy(y0, p) - mech_energy(np.zeros(4), p)
acc = np.zeros(2 * 60000 + 1)
E, *_ = run_fixed(p, acc, 1e-3, 10.0, y0)
results["T02 E_elec < initial mech energy"] = (0 < E < Emech0, (E, Emech0))

# T04 generator torque opposes motion / power balance at fixed speed
for w in (-3.0, 3.0):
    out = np.zeros(4)
    ystat = np.array([0.0, 0.0, w, w])
    pz = p.copy(); pz[5] = pz[6] = pz[7] = 0.0
    deriv(ystat, 0.0, 10.0, pz, out)
    I = gen_current(w, 10.0, p)
    tau = pd["Ke"] * I
    Pmech = tau * abs(w)
    Pbal = I * I * (pd["Rw"] + 10.0) + pd["Vd"] * I
    ok = abs(Pmech - Pbal) < 1e-9
    results[f"T04 power balance at w={w}"] = (ok, (Pmech, Pbal))

# T_eig: small-angle eigenfrequencies vs linear theory
m1, m2, l1, l2, J1 = pd["m1"], pd["m2"], pd["l1"], pd["l2"], pd["J1"]
M = np.array([[(m1 + m2) * l1 ** 2 + J1, m2 * l1 * l2], [m2 * l1 * l2, m2 * l2 ** 2]])
K = np.array([[(m1 + m2) * G * l1, 0], [0, m2 * G * l2]])
ev = np.sort(np.sqrt(np.linalg.eigvals(np.linalg.solve(M, K)).real)) / (2 * np.pi)
pc2 = pc.copy()
y = np.array([0.01, 0.01 * 1.3, 0, 0])
ts = []
th = []
for n in range(200000):
    rk4_step(y, 0.0, 0.0, 0.0, 1e12, pc2, 1e-3, k1, k2, k3, k4, tmp)
    th.append(y[0])
th = np.array(th)
spec = np.abs(np.fft.rfft(th * np.hanning(len(th))))
fr = np.fft.rfftfreq(len(th), 1e-3)
peaks = fr[1:][np.argsort(spec[1:])[-40:]]
f_lo = peaks[peaks < (ev[0] + ev[1]) / 2]; f_hi = peaks[peaks > (ev[0] + ev[1]) / 2]
fl = f_lo[np.argmax([spec[np.searchsorted(fr, x)] for x in f_lo])] if len(f_lo) else np.nan
results["T_eig mode-1 freq matches linear theory (<1%)"] = (abs(fl - ev[0]) / ev[0] < 0.01, (fl, ev))

# T13 numerical refinement: RK4 dt and DOP853 on irregular forcing, distribution-level
rng = np.random.default_rng(123)
dts = [2e-3, 1e-3, 5e-4]
Es = {d: [] for d in dts}
Edop = []
for seed in range(6):
    for d in dts:
        r = np.random.default_rng(1000 + seed)
        acc, disp, t = make_excitation(r, 120.0, d, [(0.7, 0.012)])
        E, *_ = run_fixed(p, acc, d, 12.0, np.zeros(4))
        Es[d].append(E)
    # DOP853 with interpolated forcing
    r = np.random.default_rng(1000 + seed)
    acc, disp, t = make_excitation(r, 120.0, 5e-4, [(0.7, 0.012)])
    R = 12.0

    def f(tt, yy):
        out = np.zeros(4)
        a = np.interp(tt, t, acc)
        deriv(yy, a, R, p, out)
        I = gen_current(yy[2], R, p)
        return np.append(out, I * I * R)
    sol = solve_ivp(f, (0, 120.0), np.zeros(5), method="DOP853", rtol=1e-9,
                    atol=1e-11, max_step=2e-3)
    Edop.append(sol.y[4, -1])
m = {d: np.mean(v) for d, v in Es.items()}
rel_dt = abs(m[2e-3] - m[5e-4]) / m[5e-4]
rel_dop = abs(m[1e-3] - np.mean(Edop)) / np.mean(Edop)
per_run = np.max(np.abs(np.array(Es[1e-3]) - np.array(Edop)) / np.array(Edop))
results["T13 mean energy: RK4 dt=2ms vs 0.5ms (<1%)"] = (rel_dt < 0.01, rel_dt)
results["T13 mean energy: RK4 1ms vs DOP853 (<1%)"] = (rel_dop < 0.01, rel_dop)
results["T13 (info) worst single-run RK4 vs DOP853 diff"] = (True, per_run)

for k, (ok, v) in results.items():
    print(f"[{'PASS' if ok else 'FAIL'}] {k}: {v}")
