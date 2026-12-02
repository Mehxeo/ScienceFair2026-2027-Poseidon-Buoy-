"""
Hardware-in-the-loop replay: turn simulated buoy motion into motor setpoints for the bench rig
(horizontal slide = surge, vertical slide = heave, tilt servo = pitch), so the physical
pendulum experiences the SAME hinge motion as in the ocean model. This is what makes the
rig a test of the ocean result rather than a separate experiment.

Problem: the buoy drifts slowly over large distances (up to ~2 m), far beyond a bench stroke.
The pendulum only feels ACCELERATION, and slow drift carries almost none. So, like a flight
simulator ("motion cueing"), we high-pass filter the motion at the lowest cut-off fc that fits
the rig, then CHECK the cost: the pendulum is simulated with exact vs filtered motion and the
energy difference is reported. A state is replayable only if it fits the rig AND the energy
changes by < 5 % (single and double). Nothing is silently scaled.
Edit RIG_LIMITS with your measured rig capabilities.
Usage: python3 rig_replay.py   ->  rig_setpoints/<state>.csv (t_s, x_m, z_m, tilt_rad) + summary
"""
import os, json, numpy as np
from scipy.interpolate import CubicSpline
from hydro import buoy_params
from sea import jonswap, components, hinge_motion
from scipy.signal import butter, sosfiltfilt
from sim import default_params
from ocean_sim import simulate_ocean
FCS = [0.0, 0.05, 0.08, 0.12, 0.16, 0.2, 0.25]
MAX_ENERGY_ERR = 0.05

RIG_LIMITS = dict(x_stroke_m=0.15, z_stroke_m=0.15, tilt_rad=np.radians(20),   # +/- from centre (PLACEHOLDERS)
                  x_vel=0.6, z_vel=0.6, x_acc=4.0, z_acc=4.0, tilt_rate=np.radians(90))
RATE_HZ = 100
DURATION = 120.0
STATES = [(0.5, 3.0), (0.5, 4.0), (0.5, 5.0), (1.0, 4.0), (1.0, 6.0), (1.5, 5.0), (2.0, 6.0), (3.0, 8.0)]
SEED = 4242      # replay seed (not a dev/test seed)

if __name__ == "__main__":
    bp = buoy_params()
    os.makedirs("rig_setpoints", exist_ok=True)
    summary = []
    p, _ = default_params()
    for Hs, Tp in STATES:
        wc, a, ph = components(lambda w: jonswap(w, Hs, Tp), seed=SEED)
        hm = hinge_motion(bp, wc, a, ph, DURATION, 1e-3)
        rf = np.clip(hm["t"] / 10, 0, 1)
        AX, AZ, PD = hm["ax"] * rf, hm["az"] * rf, hm["phidot"] * rf
        t = np.arange(0, DURATION, 1 / RATE_HZ)
        ramp = np.clip(t / 10, 0, 1)
        h = bp["pivot_z"]
        surge, heave, pitch = (CubicSpline(hm["vis_t"], hm[k])(t) * ramp for k in ("surge", "heave", "pitch"))
        x0 = surge + h * np.sin(pitch); z0 = heave + h * np.cos(pitch) - h
        E_ref = {sg: simulate_ocean(p, AX, AZ, PD, 1e-3, 0, 8.0, 0.0, 0.6, 1.0, np.zeros(4), 10 ** 7, sg)[0] for sg in (0, 1)}
        best = None
        for fc in FCS:
            if fc == 0:
                x, z, th, ax_, az_, pd_ = x0 - x0.mean(), z0 - z0.mean(), pitch, AX, AZ, PD
            else:
                sos_r = butter(2, fc, "highpass", fs=RATE_HZ, output="sos")
                sos_s = butter(2, fc, "highpass", fs=2000.0, output="sos")
                x, z, th = (sosfiltfilt(sos_r, v) for v in (x0, z0, pitch))
                ax_, az_, pd_ = (sosfiltfilt(sos_s, v) for v in (AX, AZ, PD))   # filtering commutes with d/dt
            d = 1 / RATE_HZ
            need = dict(x_stroke_m=np.abs(x).max(), z_stroke_m=np.abs(z).max(), tilt_rad=np.abs(th).max(),
                        x_vel=np.abs(np.gradient(x, d)).max(), z_vel=np.abs(np.gradient(z, d)).max(),
                        x_acc=np.abs(ax_).max(), z_acc=np.abs(az_).max(), tilt_rate=np.abs(np.gradient(th, d)).max())
            err = {sg: abs(simulate_ocean(p, ax_, az_, pd_, 1e-3, 0, 8.0, 0.0, 0.6, 1.0, np.zeros(4), 10 ** 7, sg)[0] - E_ref[sg]) / max(E_ref[sg], 1e-4)   # 0.1 mJ floor
                   for sg in (0, 1)}
            bad = [k for k in need if need[k] > RIG_LIMITS[k]]
            cand = dict(fc_hz=fc, exceeds=bad, energy_err_double=round(err[0], 4), energy_err_single=round(err[1], 4),
                        **{k: round(float(v), 4) for k, v in need.items()})
            if max(err.values()) > MAX_ENERGY_ERR:
                break                         # filtering now changes the physics too much; stop raising fc
            best = (cand, x, z, th)
            if not bad:
                break
        name = f"Hs{Hs}_Tp{Tp}"
        ok = best is not None and not best[0]["exceeds"]
        if ok:
            np.savetxt(f"rig_setpoints/{name}.csv", np.c_[t, best[1], best[2], best[3]], delimiter=",",
                       header="t_s,x_m,z_m,tilt_rad", comments="", fmt="%.5f")
        info = best[0] if best else cand
        summary.append(dict(state=name, replayable=ok, **info))
        print(name, "OK" if ok else "NOT REPLAYABLE", info, flush=True)
    json.dump(dict(limits={k: float(v) for k, v in RIG_LIMITS.items()}, seed=SEED, max_energy_err=MAX_ENERGY_ERR, states=summary),
              open("rig_setpoints/summary.json", "w"), indent=1)
