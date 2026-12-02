"""
Regime map: at what excitation strength does the double pendulum's nonlinearity start to help?
Broadband random horizontal shaking (0.3-1.5 Hz, flat spectrum, like the 2026 'stochastic' input),
RMS base acceleration from gentle to violent. Single (pinned elbow) vs double, same hardware,
passive load. Paired seeds. Output: results/regime_map.json / .png
"""
import json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from parallel import pool
from sim import default_params
from ocean_sim import simulate_ocean
from stats_tools import paired_compare

DT, T, SKIP = 1e-3, 150.0, 30.0
LEVELS = [0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 6.4]          # RMS base acceleration, m/s^2
SEEDS = [11, 12, 13, 14, 15, 16]
R = 8.0


def excitation(rms, seed):
    rng = np.random.default_rng(seed)
    f = np.linspace(0.3, 1.5, 120) + rng.uniform(-0.005, 0.005, 120)
    ph = rng.uniform(0, 2 * np.pi, 120)
    t = np.arange(int(2 * T / DT) + 1) * DT / 2
    a = np.zeros_like(t)
    for fi, pi in zip(f, ph):
        a += np.cos(2 * np.pi * fi * t + pi)
    return a / a.std() * rms * np.clip(t / 5, 0, 1)


def job(args):
    rms, seed = args
    ax = excitation(rms, seed); z = np.zeros_like(ax); p, _ = default_params()
    out = dict(rms=rms, seed=seed)
    for name, sg in (("double", 0), ("single", 1)):
        E, mx, lg, iv, ip = simulate_ocean(p, ax, z, z, DT, 0, R, 0.0, 0.6, 1.0, np.zeros(4), int(SKIP / DT), sg)
        out[name] = (E - lg[1, 6]) / (T - SKIP) * 1e3
        out[name + "_inactV"] = iv * 100
        out[name + "_maxdeg"] = float(np.degrees(mx))
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=len(SEEDS))
    SEEDS = list(range(11, 11 + ap.parse_args().seeds))
    with pool() as pl:
        runs = pl.map(job, [(l, s) for l in LEVELS for s in SEEDS])
    res = dict(R=R, band_hz=[0.3, 1.5], levels=LEVELS, seeds=SEEDS, by_level=[])
    for l in LEVELS:
        rr = [r for r in runs if r["rms"] == l]
        c = paired_compare([r["double"] for r in rr], [r["single"] for r in rr], f"rms {l}")
        res["by_level"].append(dict(rms=l, double_mW=float(np.mean([r["double"] for r in rr])), single_mW=float(np.mean([r["single"] for r in rr])),
                                    double_inactV=float(np.mean([r["double_inactV"] for r in rr])), single_inactV=float(np.mean([r["single_inactV"] for r in rr])),
                                    double_maxdeg=float(np.max([r["double_maxdeg"] for r in rr])), stats=c))
        b = res["by_level"][-1]
        print(l, round(b["single_mW"], 3), round(b["double_mW"], 3), "ratio", round(c.get("geo_mean_ratio", float("nan")), 3),
              "wins", c["wins"], "/", c["n"], "maxdeg", round(b["double_maxdeg"]), flush=True)
    res["runs"] = runs
    json.dump(res, open("results/regime_map.json", "w"), indent=1)
    L = [b["rms"] for b in res["by_level"]]
    rat = [b["stats"].get("geo_mean_ratio", np.nan) for b in res["by_level"]]
    lo = [b["stats"].get("ci95_geo_mean_ratio", (np.nan, np.nan))[0] for b in res["by_level"]]
    hi = [b["stats"].get("ci95_geo_mean_ratio", (np.nan, np.nan))[1] for b in res["by_level"]]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.semilogx(L, rat, "o-", color="#1f3b73"); ax.fill_between(L, lo, hi, alpha=.2, color="#1f3b73")
    ax.axhline(1, color="k", lw=.8)
    ax.set_xlabel("RMS base acceleration (m/s²), broadband 0.3–1.5 Hz"); ax.set_ylabel("double / single energy (paired)")
    ax.set_title("When does the second joint help? (same hardware, elbow free vs pinned)")
    ax.grid(alpha=.3, which="both"); fig.tight_layout(); fig.savefig("results/regime_map.png", dpi=160)
