"""
Does net-energy-aware switching beat BOTH fixed interfaces across all 25 ocean sea states?
Baselines on identical waves: always-passive (no electronics at all), always-active (pays
P_aux all the time), and an ORACLE that magically knows the best fixed choice for each record
(an upper bound no real controller can reach). Threshold tuned on DEV seeds only.
Output: results/switching.json, results/switching.png
"""
import json, os, time, numpy as np, multiprocessing as mp
from sim import default_params
from hydro import buoy_params
from sea import jonswap, components, hinge_motion
from ocean_sim import simulate_ocean
from switching import simulate_switching
from stats_tools import paired_compare, holm
from parallel import pool

DT, T = 1e-3, 300.0
HS = [0.5, 1.0, 1.5, 2.0, 3.0]; TP = [3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0]
STATES = [(h, t) for h in HS for t in TP if h / (9.81 * t ** 2 / (2 * np.pi)) <= 1 / 20]
DEV, TEST = [101, 102], [901, 902, 903]
AUX = [0.1e-3, 0.3e-3, 1.0e-3]
P_SLEEP, E_SW, TAU, HYST, DWELL, ETA, IMAX = 5e-6, 50e-6, 20.0, 0.6, 10.0, 0.85, 0.6
TH = list(np.logspace(-4, -0.5, 12))         # EMF^2 thresholds (V^2)
pick = json.load(open("results/ocean_pilot.json"))["meta"]["pick"]
R, C = pick["double_vd0.5"], pick["double_eta0.85"]


def job(args):
    Hs, Tp, seed, T = args
    bp = buoy_params(); p, _ = default_params()
    wc, a, ph = components(lambda w: jonswap(w, Hs, Tp), seed=seed)
    hm = hinge_motion(bp, wc, a, ph, T, DT)
    rf = np.clip(hm["t"] / 10, 0, 1); ax, az, pd = hm["ax"] * rf, hm["az"] * rf, hm["phidot"] * rf
    y0 = np.zeros(4)
    Ep, *_ = simulate_ocean(p, ax, az, pd, DT, 0, R, 0.0, IMAX, 1.0, y0, 10 ** 7, 0)
    Ea, *_ = simulate_ocean(p, ax, az, pd, DT, 1, 0.0, C, IMAX, ETA, y0, 10 ** 7, 0)
    out = dict(Hs=Hs, Tp=Tp, seed=seed, passive=Ep / T, active_gross=Ea / T)
    for aux in AUX:
        for j, th in enumerate(TH):
            E, fa, ns = simulate_switching(p, ax, az, pd, DT, R, C, IMAX, ETA, y0, 0, th, HYST, TAU, DWELL, aux, P_SLEEP, E_SW)
            out[f"sw_{aux}_{j}"] = E / T; out[f"fa_{aux}_{j}"] = fa; out[f"ns_{aux}_{j}"] = ns
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-seeds", type=int, default=2); ap.add_argument("--test-seeds", type=int, default=3)
    ap.add_argument("--T", type=float, default=T)
    a = ap.parse_args()
    T = a.T; DEV = list(range(101, 101 + a.dev_seeds)); TEST = list(range(901, 901 + a.test_seeds))
    t0 = time.time()
    with pool() as pl:
        runs = pl.map(job, [(h, t, s, T) for h, t in STATES for s in DEV + TEST], chunksize=1)
    dev = [r for r in runs if r["seed"] in DEV]; test = [r for r in runs if r["seed"] in TEST]
    res = dict(settings=dict(R=R, c=C, eta=ETA, P_sleep_mW=P_SLEEP * 1e3, E_switch_uJ=E_SW * 1e6, tau_s=TAU, hysteresis=HYST,
                             min_dwell_s=DWELL, thresholds_V2=TH, dev_seeds=DEV, test_seeds=TEST, T=T), by_aux={})
    for aux in AUX:
        # tune: maximise mean normalised net energy over DEV records (best fixed choice per record = 1)
        def score(j):
            s = 0.0
            for r in dev:
                best = max(r["passive"], r["active_gross"] - aux)
                s += r[f"sw_{aux}_{j}"] / best if best > 0 else 0.0
            return s
        jb = max(range(len(TH)), key=score)
        per_state = lambda f: np.array([np.mean([f(r) for r in test if (r["Hs"], r["Tp"]) == st]) for st in STATES])
        sw = per_state(lambda r: r[f"sw_{aux}_{jb}"]) * 1e3
        pa = per_state(lambda r: r["passive"]) * 1e3
        ac = per_state(lambda r: r["active_gross"] - aux) * 1e3
        orc = per_state(lambda r: max(r["passive"], r["active_gross"] - aux)) * 1e3
        cmp = {"switching vs always-passive": paired_compare(sw, pa), "switching vs always-active": paired_compare(sw, ac)}
        adj = holm([v["wilcoxon_p"] for v in cmp.values()])
        for v, q in zip(cmp.values(), adj):
            v["wilcoxon_p_holm"] = q
        res["by_aux"][f"{aux*1e3:g} mW"] = dict(
            threshold_V2=TH[jb], comparisons=cmp,
            states_switching_beats_both=int(np.sum((sw >= pa - 1e-6) & (sw >= ac - 1e-6))), states=len(STATES),
            mean_mW=dict(passive=float(pa.mean()), active=float(ac.mean()), switching=float(sw.mean()), oracle=float(orc.mean())),
            fraction_of_oracle=float(sw.sum() / orc.sum()),
            mean_time_active=float(np.mean([r[f"fa_{aux}_{jb}"] for r in test])),
            rows=[dict(Hs=s[0], Tp=s[1], passive_mW=float(a_), active_mW=float(b_), switching_mW=float(c_), oracle_mW=float(d_))
                  for s, a_, b_, c_, d_ in zip(STATES, pa, ac, sw, orc)])
        m = res["by_aux"][f"{aux*1e3:g} mW"]
        print(f"aux {aux*1e3:g} mW: th={TH[jb]:.2e}  mean mW passive {m['mean_mW']['passive']:.3f} active {m['mean_mW']['active']:.3f} "
              f"switching {m['mean_mW']['switching']:.3f} oracle {m['mean_mW']['oracle']:.3f}  ({m['fraction_of_oracle']*100:.0f}% of oracle), "
              f"beats-or-ties both in {m['states_switching_beats_both']}/{len(STATES)}, active {m['mean_time_active']*100:.0f}% of time", flush=True)
        for k, v in cmp.items():
            print("   ", k, {x: (round(y, 4) if isinstance(y, float) else y) for x, y in v.items() if x in ("median_diff", "wins", "losses", "wilcoxon_p_holm")})
    json.dump(res, open("results/switching.json", "w"), indent=1, default=float)
    json.dump(dict(runs=runs, thresholds_V2=TH, aux_W=AUX), open("results/switching_raw_runs.json", "w"), default=float)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, len(AUX), figsize=(15, 4.2), sharey=True)
    for axp, aux in zip(axs, AUX):
        m = res["by_aux"][f"{aux*1e3:g} mW"]; rows = m["rows"]
        x = np.arange(len(rows)); lab = [f"{r['Hs']}/{r['Tp']:g}" for r in rows]
        axp.plot(x, [max(r["passive_mW"], 1e-4) for r in rows], "--", color="#d98b1f", label="always passive")
        axp.plot(x, [max(r["active_mW"], 1e-4) for r in rows], ":", color="#1f9e74", label="always active")
        axp.plot(x, [max(r["switching_mW"], 1e-4) for r in rows], "-o", ms=3, color="#1f3b73", label="switching")
        axp.set_yscale("log"); axp.set_xticks(x, lab, rotation=90, fontsize=7); axp.grid(alpha=.3, which="both")
        axp.set_title(f"controller {aux*1e3:g} mW: switching = {m['fraction_of_oracle']*100:.0f}% of oracle", fontsize=10)
        axp.set_xlabel("Hs (m) / Tp (s)")
    axs[0].set_ylabel("net mean power (mW, log; ≤0 drawn at 1e-4)"); axs[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig("results/switching.png", dpi=150)
    print(f"done {time.time()-t0:.0f}s")
