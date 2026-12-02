"""Verification suite for ocean mode. Run: python3 tests_ocean.py"""
import logging, numpy as np
logging.getLogger("capytaine").setLevel(logging.ERROR)
from sim import default_params, simulate, make_excitation
from hydro import buoy_params, hydrostatics, bem, raos, mass_props, natural_periods, RHO, G
from sea import jonswap, components, hinge_motion
from ocean_sim import simulate_ocean

res = {}
bp = buoy_params()
p, pd = default_params()

# O1 hydrostatics: analytic vs Capytaine's own computation from the mesh
import capytaine as cpt
r, d, fb, zg = bp["radius"], bp["draft"], bp["freeboard"], bp["zg"]
mesh = cpt.mesh_vertical_cylinder(length=d + fb, radius=r, center=(0, 0, (fb - d) / 2), resolution=bp["mesh_res"])
body = cpt.FloatingBody(mesh=mesh, dofs=cpt.rigid_body_dofs(rotation_center=(0, 0, zg)),
                        center_of_mass=(0, 0, zg)).immersed_part()
Kc = np.asarray(body.compute_hydrostatic_stiffness(rho=RHO)).reshape(6, 6) if not hasattr(
    body.compute_hydrostatic_stiffness(rho=RHO), "sel") else body.compute_hydrostatic_stiffness(rho=RHO).values
Ca = hydrostatics(bp)
e33 = abs(Kc[2, 2] - Ca[1, 1]) / Ca[1, 1]
e55 = abs(Kc[4, 4] - Ca[2, 2]) / Ca[2, 2]
V, m, I55 = mass_props(bp)
res["O1 heave stiffness, mesh vs exact (<2%)"] = (e33 < 0.02, round(e33, 4))
res["O1 pitch stiffness, mesh vs exact (<5%)"] = (e55 < 0.05, round(e55, 4))
res["O1 displaced volume vs exact (<2%)"] = (abs(body.volume - V) / V < 0.02, (round(body.volume, 4), round(V, 4)))

# O2 long-wave limits: buoy follows the surface (heave -> 1, pitch -> wave slope k, surge -> 1)
w0 = np.array([0.20])
X = raos(bp, w0)[0]
k = w0[0] ** 2 / G
res["O2 heave RAO -> 1 for long waves (+/-5%)"] = (abs(abs(X[1]) - 1) < 0.05, round(abs(X[1]), 3))
res["O2 surge RAO -> 1 for long waves (+/-10%)"] = (abs(abs(X[0]) - 1) < 0.10, round(abs(X[0]), 3))
res["O2 pitch RAO -> k for long waves (+/-15%)"] = (abs(abs(X[2]) / k - 1) < 0.15, round(abs(X[2]) / k, 3))

# O3 mesh convergence of added mass
wt = np.array([1.5])
A1, _, _ = bem(buoy_params(mesh_res=(4, 24, 10)), wt)
A2, _, _ = bem(bp, wt)
ea = max(abs(A1[0, 1, 1] - A2[0, 1, 1]) / A2[0, 1, 1], abs(A1[0, 2, 2] - A2[0, 2, 2]) / A2[0, 2, 2])
res["O3 added mass changes <5% when mesh refined"] = (ea < 0.05, round(ea, 4))

# O4 reduces exactly to the bench model when the buoy neither heaves nor pitches
rng = np.random.default_rng(3)
acc, disp, t = make_excitation(rng, 60.0, 1e-3, [(0.7, 0.012)])
z3 = np.zeros((1, 1, 2)); zb = np.zeros(1, np.int64); zg2 = np.zeros((1, 1)); zo = np.zeros(1, np.int64)
Eb, *_ = simulate(p, acc, 1e-3, np.array([16.0]), 0, 0, np.zeros(3), z3, zb, zg2, zo, 0.5, 4.0, np.zeros(4), 0.0, 0.0, 1000)
Eo, *_ = simulate_ocean(p, acc, np.zeros_like(acc), np.zeros_like(acc), 1e-3, 0, 16.0, 0.0, 0.6, 1.0, np.zeros(4), 1000)
res["O4 ocean model == bench model when buoy is level (<1e-9)"] = (abs(Eo - Eb) / Eb < 1e-9, (Eo, Eb))

# O5 calm sea -> zero energy
zz = np.zeros(2 * 20000 + 1)
E0, *_ = simulate_ocean(p, zz, zz, zz, 1e-3, 0, 16.0, 0.0, 0.6, 1.0, np.zeros(4), 1000)
res["O5 calm sea gives exactly zero energy"] = (E0 == 0.0, E0)

# O6 spectrum: area under JONSWAP equals Hs^2/16
ww = np.linspace(0.05, 8, 40000)
for Hs, Tp in ((1.0, 6.0), (2.5, 10.0)):
    m0 = np.trapezoid(jonswap(ww, Hs, Tp), ww)
    res[f"O6 JONSWAP m0 = Hs^2/16 (Hs={Hs}, Tp={Tp}) (+/-2%)"] = (abs(m0 / (Hs ** 2 / 16) - 1) < 0.02, round(m0 / (Hs ** 2 / 16), 4))

# O7 time step convergence in a real sea state, and O8 one-way coupling check
S = lambda w: jonswap(w, 1.5, 6.0)
wc, a, ph = components(S, seed=11)
out = {}
for dt in (1e-3, 5e-4):
    hm = hinge_motion(bp, wc, a, ph, 120.0, dt)
    E, mx, log, *_ = simulate_ocean(p, hm["ax"], hm["az"], hm["phidot"], dt, 0, 16.0, 0.0, 0.6, 1.0, np.zeros(4), 1000)
    out[dt] = E
    if dt == 1e-3:
        hm1 = hm
rel = abs(out[1e-3] - out[5e-4]) / out[5e-4]
res["O7 energy converged in time step, ocean run (<1%)"] = (rel < 0.01, round(rel, 6))
# pendulum hinge force (upper bound) vs buoy inertial force
Fp = (pd["m1"] + pd["m2"]) * (G + np.abs(hm1["az"]).max() + np.abs(hm1["ax"]).max()) * 3
Fb = m * np.abs(hm1["ax"]).max() + mass_props(bp)[1] * G * 0
ratio = Fp / (m * G)
res["O8 pendulum force <2% of buoy weight (one-way coupling valid)"] = (ratio < 0.02, round(ratio, 4))

# O9 ENERGY AUDIT (independent check of the equations of motion).
# Frictionless, generator open-circuit, buoy moving with smooth known accelerations.
# Mechanical energy H = T + U(q,t), U = -g_e(t)*(first moments . cos) + a_x(t)*(first moments . sin).
# Exact law: dH/dt = dU/dt|explicit. A sign or term error in the dynamics breaks this.
from sim import default_params as _dp
pf, pfd = _dp(c1=0.0, c2=0.0, tauc=0.0)
dt9, T9 = 2e-4, 20.0
n9 = int(T9 / dt9)
tt = np.arange(2 * n9 + 1) * dt9 / 2
w_a, w_z = 2 * np.pi / 3.1, 2 * np.pi / 2.3
AX, AZ = 1.2 * np.sin(w_a * tt), 0.9 * np.sin(w_z * tt)
dAX, dAZ = 1.2 * w_a * np.cos(w_a * tt), 0.9 * w_z * np.cos(w_z * tt)
m1_, m2_, l1_, l2_, J1_ = pfd["m1"], pfd["m2"], pfd["l1"], pfd["l2"], pfd["J1"]
for single in (0, 1):
    _, _, lg, *_ = simulate_ocean(pf, AX, AZ, np.zeros_like(tt), dt9, 0, 0.0, 0.0, 0.6, 1.0,
                                  np.array([0.6, -0.4, 0.0, 0.0]), 1, single)
    t_, a1, a2, v1, v2 = lg[:-1, 0], lg[:-1, 1], lg[:-1, 2], lg[:-1, 3], lg[:-1, 4]
    k = np.rint(t_ / dt9 * 2).astype(int) + 2      # inputs at end of each step
    ge, ax_, dge, dax = 9.81 + AZ[k], AX[k], dAZ[k], dAX[k]
    if single:
        L = l1_ + l2_; I = m1_ * l1_ ** 2 + m2_ * L ** 2 + J1_; Sm = m1_ * l1_ + m2_ * L
        H = 0.5 * I * v1 ** 2 - ge * Sm * np.cos(a1) + ax_ * Sm * np.sin(a1)
        dU = -dge * Sm * np.cos(a1) + dax * Sm * np.sin(a1)
    else:
        Tk = 0.5 * ((m1_ + m2_) * l1_ ** 2 + J1_) * v1 ** 2 + m2_ * l1_ * l2_ * np.cos(a1 - a2) * v1 * v2 + 0.5 * m2_ * l2_ ** 2 * v2 ** 2
        C = (m1_ + m2_) * l1_ * np.cos(a1) + m2_ * l2_ * np.cos(a2)
        Sn = (m1_ + m2_) * l1_ * np.sin(a1) + m2_ * l2_ * np.sin(a2)
        H = Tk - ge * C + ax_ * Sn
        dU = -dge * C + dax * Sn
    work = np.concatenate([[0], np.cumsum(0.5 * (dU[1:] + dU[:-1]) * np.diff(t_))])
    resid = np.abs((H - H[0]) - work).max() / max(np.abs(work).max(), 1e-12)
    res[f"O9 energy audit, {'single' if single else 'double'} pendulum in moving buoy (<1e-3)"] = (resid < 1e-3, float(f"{resid:.2e}"))

# O10 single (pinned-elbow) pendulum: small-angle period matches compound-pendulum theory
Lf = pfd["l1"] + pfd["l2"]
I = pfd["m1"] * pfd["l1"] ** 2 + pfd["m2"] * Lf ** 2 + pfd["J1"]; Sm = pfd["m1"] * pfd["l1"] + pfd["m2"] * Lf
T_th = 2 * np.pi * np.sqrt(I / (Sm * 9.81))
z = np.zeros(2 * 30000 + 1)
_, _, lg, *_ = simulate_ocean(pf, z, z, z, 1e-3, 0, 0.0, 0.0, 0.6, 1.0, np.array([0.02, 0.02, 0, 0]), 1, 1)
th = lg[:-1, 1]; zc = np.where((th[:-1] < 0) & (th[1:] >= 0))[0]
T_sim = np.mean(np.diff(zc)) * 1e-3
res["O10 single-pendulum period = compound-pendulum theory (<0.5%)"] = (abs(T_sim / T_th - 1) < 0.005, (round(T_sim, 4), round(T_th, 4)))

# O11 double pendulum: small-angle normal-mode frequencies match the linearised eigenproblem
Mm = np.array([[(pfd["m1"] + pfd["m2"]) * pfd["l1"] ** 2 + pfd["J1"], pfd["m2"] * pfd["l1"] * pfd["l2"]],
               [pfd["m2"] * pfd["l1"] * pfd["l2"], pfd["m2"] * pfd["l2"] ** 2]])
Kk = np.diag([(pfd["m1"] + pfd["m2"]) * 9.81 * pfd["l1"], pfd["m2"] * 9.81 * pfd["l2"]])
from scipy.linalg import eigh; ev, V = eigh(Kk, Mm)
ok11 = []
for j in range(2):
    y0 = np.array([*(0.01 * V[:, j] / np.abs(V[:, j]).max()), 0, 0])
    _, _, lg, *_ = simulate_ocean(pf, z, z, z, 1e-3, 0, 0.0, 0.0, 0.6, 1.0, y0, 1, 0)
    th = lg[:-1, 1]; zc = np.where((th[:-1] < 0) & (th[1:] >= 0))[0]
    ok11.append((np.mean(np.diff(zc)) * 1e-3, 2 * np.pi / np.sqrt(ev[j])))
e11 = max(abs(a_ / b_ - 1) for a_, b_ in ok11)
res["O11 double-pendulum normal-mode periods = linear theory (<0.5%)"] = (e11 < 0.005, [tuple(round(x, 4) for x in q) for q in ok11])

# O12 inactive-time metrics: calm sea -> 100% inactive by both definitions
_, _, _, iv, ip = simulate_ocean(p, z, z, z, 1e-3, 0, 8.0, 0.0, 0.6, 1.0, np.zeros(4), 1000)
res["O12 calm sea counted as 100% inactive"] = (iv == 1.0 and ip == 1.0, (iv, ip))

tp = natural_periods(bp, np.linspace(0.5, 8, 80))
print("Buoy natural periods (s):", {k: round(v, 2) for k, v in tp.items()})
for k_, (ok, v) in res.items():
    print(f"[{'PASS' if ok else 'FAIL'}] {k_}: {v}")
