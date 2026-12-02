"""
Frequency response: is the double pendulum really 'broadband'? (tests the 2026 poster claim)

A) BENCH: harmonic horizontal shaking (what the rig does), single vs double, slow UP and DOWN
   sweeps. Nonlinear oscillators can have two stable responses at one frequency (jump /
   hysteresis); sweeping both ways exposes it. Metric: half-power bandwidth.
B) OCEAN: regular waves of fixed height hitting the buoy, period 2.5-12 s.
Outputs: results/freq_response.json, results/freq_response.png
"""
import json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sim import default_params
from hydro import buoy_params
from sea import hinge_motion
from ocean_sim import simulate_ocean

DT = 1e-3
p, pd = default_params()
try:
    R = json.load(open("results/ocean_pilot.json"))["meta"]["pick"]["double_vd0.5"]
except Exception:
    R = 8.0
A_BENCH = 0.6           # m/s^2 base acceleration amplitude (set to your rig's measured value)
F = np.round(np.linspace(0.30, 1.60, 27), 3)
T_DWELL, T_SKIP = 60.0, 30.0


def harmonic(f, T):
    t = np.arange(int(2 * T / DT) + 1) * DT / 2
    return A_BENCH * np.sin(2 * np.pi * f * t)


def sweep(freqs, single):
    y = np.zeros(4); y[0] = 0.01
    out = []
    for f in freqs:
        ax = harmonic(f, T_DWELL); z = np.zeros_like(ax)
        n = int(T_DWELL / DT)
        E, _, lg, iv, _ = simulate_ocean(p, ax, z, z, DT, 0, R, 0.0, 0.6, 1.0, y, 1, single)
        out.append((E - lg[int(T_SKIP / DT), 6]) / (T_DWELL - T_SKIP) * 1e3)
        # carry the final state into the next frequency (that is what makes it a sweep)
        y = lg[n - 1, 1:5].copy()
        if single:
            y[1], y[3] = y[0], y[2]
    return np.array(out)


def half_power_band(f, P):
    """Width between the half-power crossings, linearly interpolated between grid points."""
    P = np.asarray(P, float)
    if P.max() <= 0:
        return 0.0
    h = 0.5 * P.max(); k = int(P.argmax())
    i = k
    while i > 0 and P[i - 1] >= h: i -= 1
    j = k
    while j < len(P) - 1 and P[j + 1] >= h: j += 1
    lo = f[i] if i == 0 else f[i - 1] + (h - P[i - 1]) / (P[i] - P[i - 1]) * (f[i] - f[i - 1])
    hi = f[j] if j == len(P) - 1 else f[j] + (P[j] - h) / (P[j] - P[j + 1]) * (f[j + 1] - f[j])
    return float(hi - lo)


res = dict(A_bench=A_BENCH, R=R, freqs_hz=F.tolist(), bench={})
for name, sg in (("double", 0), ("single", 1)):
    up = sweep(F, sg); dn = sweep(F[::-1], sg)[::-1]
    res["bench"][name] = dict(up_mW=up.tolist(), down_mW=dn.tolist(),
                              half_power_bandwidth_hz_up=half_power_band(F, up),
                              half_power_bandwidth_hz_down=half_power_band(F, dn),
                              peak_mW=float(max(up.max(), dn.max())), mean_over_band_mW=float(np.mean((up + dn) / 2)))
    print(name, {k: v for k, v in res["bench"][name].items() if not k.endswith("_mW") or k.startswith(("peak", "mean"))}, flush=True)

# ---- B) ocean regular waves ----
bp = buoy_params()
H = 0.3
TPS = np.round(np.linspace(2.5, 12, 20), 2)
res["ocean"] = dict(H_m=H, periods_s=TPS.tolist())
for name, sg in (("double", 0), ("single", 1)):
    P = []
    for Tw in TPS:
        w = 2 * np.pi / Tw
        hm = hinge_motion(bp, np.array([w]), np.array([H / 2]), np.array([0.0]), 120.0, DT)
        ramp = np.clip(hm["t"] / 10, 0, 1)
        E, _, lg, *_ = simulate_ocean(p, hm["ax"] * ramp, hm["az"] * ramp, hm["phidot"] * ramp, DT, 0, R, 0.0, 0.6, 1.0,
                                      np.zeros(4), int(40 / DT), sg)
        P.append((E - lg[1, 6]) / (120 - 40) * 1e3)
    res["ocean"][name + "_mW"] = P
json.dump(res, open("results/freq_response.json", "w"), indent=1)

fig, ax = plt.subplots(1, 2, figsize=(12, 4.4))
for name, col in (("single", "#b48ad8"), ("double", "#1f3b73")):
    b = res["bench"][name]
    ax[0].plot(F, b["up_mW"], "-o", ms=3, color=col, label=f"{name} (sweep up)")
    ax[0].plot(F, b["down_mW"], "--", color=col, label=f"{name} (sweep down)")
    ax[1].semilogy(TPS, np.maximum(res["ocean"][name + "_mW"], 1e-5), "-o", ms=3, color=col, label=name)
ax[0].set_xlabel("shaking frequency (Hz)"); ax[0].set_ylabel("mean power (mW)")
ax[0].set_title(f"Bench: harmonic shaking, {A_BENCH} m/s², passive {R:g} Ω\n                f"double {res['bench']['double']['half_power_bandwidth_hz_up']:.2f} Hz, single {res['bench']['single']['half_power_bandwidth_hz_up']:.2f} Hz")
ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
ax[1].set_xlabel("wave period (s)"); ax[1].set_ylabel("mean power (mW, log)")
ax[1].set_title(f"Ocean: regular waves H = {H} m on the 1 m buoy (passive)")
ax[1].legend(fontsize=8); ax[1].grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig("results/freq_response.png", dpi=160)
print("saved")
