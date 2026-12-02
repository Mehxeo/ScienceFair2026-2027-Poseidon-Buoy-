"""All result figures, rebuilt from the JSON files in results/ (no simulation here)."""
import json, os, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
NAVY, LAV, ORANGE, GREEN = "#1f3b73", "#b48ad8", "#d98b1f", "#1f9e74"

d = json.load(open("results/ocean_pilot.json")); rows = d["rows"]
HS = sorted({r["Hs"] for r in rows}); TP = sorted({r["Tp"] for r in rows})


def grid(fn):
    g = np.full((len(HS), len(TP)), np.nan)
    for r in rows:
        g[HS.index(r["Hs"]), TP.index(r["Tp"])] = fn(r)
    return g


def heat(ax, g, title, cmap, norm, fmt, label):
    im = ax.imshow(g, origin="lower", cmap=cmap, norm=norm, aspect="auto")
    for i in range(len(HS)):
        for j in range(len(TP)):
            v = g[i, j]
            ax.text(j, i, "too steep" if np.isnan(v) else fmt(v), ha="center", va="center", fontsize=7.5,
                    color="#999" if np.isnan(v) else "k")
    ax.set_xticks(range(len(TP)), TP); ax.set_yticks(range(len(HS)), HS)
    ax.set_xlabel("Peak period Tp (s)"); ax.set_ylabel("Significant wave height Hs (m)"); ax.set_title(title, fontsize=10)
    plt.colorbar(im, ax=ax, label=label)


# 1) break-even controller budget (double pendulum, eta 0.85) + power curves
fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.6))
heat(ax[0], grid(lambda r: r["double_breakeven_aux_eta0.85_mW"]),
     "Break-even controller budget (mW), double pendulum, η = 0.85\nactive beats passive if its controller uses less than this",
     "YlGnBu", matplotlib.colors.LogNorm(0.03, 8), lambda v: f"{v:.2f}", "mW")
for hs, m in zip(HS, "osD^v"):
    rr = [r for r in rows if r["Hs"] == hs]; t = [r["Tp"] for r in rr]
    ax[1].semilogy(t, [max(r["double_passive_mW"], 1e-4) for r in rr], m + "--", color=ORANGE)
    ax[1].semilogy(t, [max(r["double_active_net_eta0.85_mW"], 1e-4) for r in rr], m + "-", color=GREEN, label=f"Hs {hs} m")
ax[1].set_xlabel("Peak period Tp (s)"); ax[1].set_ylabel("mean power (mW, log)")
ax[1].set_title("Double pendulum. Solid: active net (0.3 mW controller). Dashed: passive.\nValues ≤ 0 drawn at the floor (10⁻⁴)", fontsize=10)
ax[1].legend(fontsize=8); ax[1].grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig("results/ocean_breakeven_map.png", dpi=160); plt.close(fig)

# 2) single vs double in the buoy (the 2026 comparison)
fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.6))
heat(ax[0], grid(lambda r: r["double_active_net_eta0.85_mW"] / r["single_active_net_eta0.85_mW"]
                 if r["single_active_net_eta0.85_mW"] > 0 and r["double_active_net_eta0.85_mW"] > 0 else np.nan),
     "Double ÷ single energy, active interface\n(< 1 means the pinned-elbow single pendulum harvested more)",
     "RdBu", matplotlib.colors.TwoSlopeNorm(1.0, 0.8, 1.2), lambda v: f"{v:.2f}", "ratio")
heat(ax[1], grid(lambda r: r["double_passive_inactive_V_pct"] - r["single_passive_inactive_V_pct"]),
     "Inactive time (EMF < 0.05 V): double minus single\n(percentage points; > 0 means double idles more)",
     "RdBu_r", matplotlib.colors.TwoSlopeNorm(0, -3, 3), lambda v: f"{v:+.1f}", "pp")
fig.tight_layout(); fig.savefig("results/ocean_single_vs_double.png", dpi=160); plt.close(fig)

# 3) frequency response (bench sweep + ocean regular waves)
if os.path.exists("results/freq_response.json"):
    f = json.load(open("results/freq_response.json")); F = f["freqs_hz"]
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.4))
    for name, col in (("single", LAV), ("double", NAVY)):
        b = f["bench"][name]
        ax[0].plot(F, b["up_mW"], "-o", ms=3, color=col, label=f"{name}: sweep up (half-power width {b['half_power_bandwidth_hz_up']:.3f} Hz)")
        ax[0].plot(F, b["down_mW"], "--", color=col, label=f"{name}: sweep down")
        ax[1].semilogy(f["ocean"]["periods_s"], np.maximum(f["ocean"][name + "_mW"], 1e-5), "-o", ms=3, color=col, label=name)
    ax[0].set_xlabel("shaking frequency (Hz)"); ax[0].set_ylabel("mean power (mW)")
    ax[0].set_title(f"Bench: harmonic shaking {f['A_bench']} m/s², passive {f['R']:g} Ω", fontsize=10)
    ax[0].legend(fontsize=7.5); ax[0].grid(alpha=.3)
    ax[1].set_xlabel("wave period (s)"); ax[1].set_ylabel("mean power (mW, log)")
    ax[1].set_title(f"Ocean: regular waves H = {f['ocean']['H_m']} m, passive (values ≤ 0 drawn at 10⁻⁵)", fontsize=10)
    ax[1].legend(fontsize=8); ax[1].grid(alpha=.3, which="both")
    fig.tight_layout(); fig.savefig("results/freq_response.png", dpi=160); plt.close(fig)
print("figures written")
