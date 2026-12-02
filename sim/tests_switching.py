"""Checks for switching.py. S1/S2: with the threshold forced, it must reproduce always-passive
and always-active exactly (same energy, aux accounted). S3: calm sea -> stays asleep and pays only P_sleep."""
import numpy as np
from sim import default_params
from hydro import buoy_params
from sea import jonswap, components, hinge_motion
from ocean_sim import simulate_ocean
from switching import simulate_switching

DT, T = 1e-3, 120.0
p, _ = default_params()
bp = buoy_params()
wc, a, ph = components(lambda w: jonswap(w, 1.5, 5.0), seed=55)
hm = hinge_motion(bp, wc, a, ph, T, DT)
rf = np.clip(hm["t"] / 10, 0, 1); ax, az, pd = hm["ax"] * rf, hm["az"] * rf, hm["phidot"] * rf
R, c, eta, aon, asl = 8.0, 0.04, 0.85, 0.3e-3, 5e-6
res = {}
Ep, *_ = simulate_ocean(p, ax, az, pd, DT, 0, R, 0.0, 0.6, 1.0, np.zeros(4), 10 ** 7, 0)
Es, fa, ns = simulate_switching(p, ax, az, pd, DT, R, c, 0.6, eta, np.zeros(4), 0, 1e12, 0.6, 10.0, 5.0, aon, asl, 0.0)
res["S1 threshold = inf  ->  identical to passive (minus sleep power)"] = (abs(Es - (Ep - asl * T)) < 1e-9 and fa == 0.0, (Es, Ep - asl * T))
Ea, *_ = simulate_ocean(p, ax, az, pd, DT, 1, 0.0, c, 0.6, eta, np.zeros(4), 10 ** 7, 0)
Es2, fa2, ns2 = simulate_switching(p, ax, az, pd, DT, R, c, 0.6, eta, np.zeros(4), 0, -1.0, 0.6, 10.0, 0.0, aon, asl, 0.0)
# switches on after the first step, so allow the first millisecond of difference
res["S2 threshold = -1  ->  matches always-active (minus controller power)"] = (abs(Es2 - (Ea - aon * T)) / abs(Ea) < 1e-3 and fa2 > 0.999, (Es2, Ea - aon * T))
z = np.zeros_like(ax)
Es3, fa3, ns3 = simulate_switching(p, z, z, z, DT, R, c, 0.6, eta, np.zeros(4), 0, 1e-4, 0.6, 10.0, 5.0, aon, asl, 1e-4)
res["S3 calm sea: never wakes, pays only sleep power"] = (fa3 == 0 and ns3 == 0 and abs(Es3 + asl * T) < 1e-12, (Es3, fa3, ns3))
fails = 0
for k, (ok, v) in res.items():
    print(f"[{'PASS' if ok else 'FAIL'}] {k}: {v}"); fails += not ok
raise SystemExit(fails)
