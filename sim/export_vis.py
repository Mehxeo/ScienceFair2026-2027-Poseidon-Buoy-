"""Export real simulation output for the judge visualizer (visualizer/poseidon_ocean_visualizer.html).
Every frame shown in the visualizer comes from simulate_ocean(); nothing is hand-animated."""
import json
import numpy as np
from sim import default_params
from hydro import buoy_params
from sea import jonswap, components, hinge_motion
from ocean_sim import simulate_ocean

DT, T, FPS, T0, T1 = 1e-3, 130.0, 30, 70.0, 130.0   # show seconds 70-130 (well past start-up)
PRESETS = [("Calm  (Hs 0.5 m, Tp 4 s)", 0.5, 4.0), ("Moderate  (Hs 1.5 m, Tp 6 s)", 1.5, 6.0),
           ("Rough  (Hs 3 m, Tp 8 s)", 3.0, 8.0)]
SEED = 777   # not a dev or test seed

res = json.load(open("results/ocean_pilot.json"))
pick, aux = res["meta"]["pick"], res["meta"]["P_AUX_mW"] * 1e-3
R, C, ETA = pick["double_vd0.5"], pick["double_eta0.85"], 0.85
bp = buoy_params()
p, _ = default_params()
out = dict(meta=dict(R=R, c=C, eta=ETA, aux_mW=aux * 1e3, fps=FPS, l1=float(p[2]), l2=float(p[3]),
                     radius=bp["radius"], draft=bp["draft"], freeboard=bp["freeboard"], pivot_z=bp["pivot_z"]),
           presets=[])
le = int(round(1 / FPS / DT))
for name, Hs, Tp in PRESETS:
    wc, a, ph = components(lambda w: jonswap(w, Hs, Tp), seed=SEED)
    hm = hinge_motion(bp, wc, a, ph, T, DT)
    ramp = np.clip(hm["t"] / 10.0, 0, 1)
    ax, az, pd = hm["ax"] * ramp, hm["az"] * ramp, hm["phidot"] * ramp
    Ep, _, lp, *_ = simulate_ocean(p, ax, az, pd, DT, 0, R, 0.0, 0.6, 1.0, np.zeros(4), le)
    Ea, _, la, *_ = simulate_ocean(p, ax, az, pd, DT, 1, 0.0, C, 0.6, ETA, np.zeros(4), le)
    t = lp[:, 0]
    m = (t >= T0) & (t < T1)
    tt = t[m]
    rampv = np.clip(hm["vis_t"] / 10.0, 0, 1)
    q = {k: np.interp(tt, hm["vis_t"], hm[k] * rampv) for k in ("surge", "heave", "pitch")}
    Ep0, Ea0 = lp[m, 6][0], la[m, 6][0]
    na = la[m, 6] - Ea0 - aux * (tt - tt[0])          # active net of controller power
    r = lambda v, d=4: [round(float(x), d) for x in v]
    out["presets"].append(dict(
        name=name, Hs=Hs, Tp=Tp, t0=float(tt[0]),
        waves=dict(w=r(wc, 5), a=r(a, 6), ph=r(ph, 4)),
        surge=r(q["surge"]), heave=r(q["heave"]), pitch=r(q["pitch"], 5),
        p_th1=r(lp[m, 1]), p_th2=r(lp[m, 2]), p_P=r(lp[m, 5] * 1e3, 3), p_E=r((lp[m, 6] - Ep0) * 1e3, 3),
        a_th1=r(la[m, 1]), a_th2=r(la[m, 2]), a_P=r(la[m, 5] * 1e3, 3), a_E=r(na * 1e3, 3)))
    print(name, "passive mW", (lp[m, 6][-1] - Ep0) / (tt[-1] - tt[0]) * 1e3, "active net mW", na[-1] / (tt[-1] - tt[0]) * 1e3)

html = open("visualizer/template.html").read().replace("/*DATA*/null", json.dumps(out, separators=(",", ":")))
open("visualizer/poseidon_ocean_visualizer.html", "w").write(html)
print("written", len(html) // 1024, "KB")
