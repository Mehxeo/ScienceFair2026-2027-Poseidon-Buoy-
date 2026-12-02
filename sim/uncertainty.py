"""
Uncertainty propagation: do the conclusions survive the measurement errors in the hardware numbers?

Each 'draw' perturbs the pendulum/generator parameters by their measurement uncertainty
(from data/rig_params.json "sd" fields; if a value has no sd, or the file does not exist yet, a
stated default relative uncertainty is used and the result is labelled ASSUMED-UNCERTAINTY).
For every draw, H1-H4 are recomputed on the DEVELOPMENT seeds only (never test seeds), with the
frozen settings from results/ocean_pilot.json. Output: how often each conclusion holds.

  python3 uncertainty.py --draws 200            # ~3.5 CPU-hours; scales with cores
  python3 uncertainty.py --selftest              # sd = 0 must reproduce the campaign exactly
Output: results/uncertainty.json, results/uncertainty.png
"""
import argparse, json, os, time
import numpy as np
from sim import default_params, load_measured, param_source, P_NAMES
from hydro import buoy_params
from sea import jonswap, components, hinge_motion
from ocean_sim import simulate_ocean
from parallel import pool

DT = 1e-3
# default relative 1-sigma uncertainties if not measured (stated, conservative-ish guesses)
DEFAULT_REL_SD = dict(m1=0.02, m2=0.02, l1=0.01, l2=0.01, J1=0.20, c1=0.30, c2=0.30, tauc=0.30,
                      Ke=0.05, Rw=0.05, Vd=0.10, eta=0.05)
AUX_W = 0.3e-3
AUX_REL_SD = 0.30          # controller power: +-30 % until measured with the PPK2


def sd_table():
    """Absolute 1-sigma for each parameter: measured sd if given, else default relative sd."""
    _, base = default_params()
    raw = {}
    path = os.environ.get("POSEIDON_PARAMS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "rig_params.json")
    if os.path.exists(path) and os.environ.get("POSEIDON_PARAMS", "").lower() != "none":
        raw = json.load(open(path))
    out, source = {}, {}
    for k in DEFAULT_REL_SD:
        e = raw.get(k)
        if isinstance(e, dict) and e.get("sd", 0) > 0:
            out[k] = float(e["sd"]); source[k] = "measured sd"
        else:
            out[k] = DEFAULT_REL_SD[k] * abs(base[k]); source[k] = f"assumed {DEFAULT_REL_SD[k]:.0%}"
    return base, out, source


def draw_params(rng, base, sd, scale=1.0):
    p = dict(base)
    for k, s in sd.items():
        v = base[k] + scale * s * rng.standard_normal()
        p[k] = max(v, 1e-9 if k in ("m1", "m2", "l1", "l2", "Ke", "Rw") else 0.0)
    p["eta"] = min(p["eta"], 1.0)
    return p


def job(args):
    """One development record: compute the wave motion once, then run every draw on it."""
    Hs, Tp, seed, T, draws, scale, picks, rng_seed = args
    bp = buoy_params()
    wc, a, ph = components(lambda w: jonswap(w, Hs, Tp), seed=seed)
    hm = hinge_motion(bp, wc, a, ph, T, DT)
    rf = np.clip(hm["t"] / 10, 0, 1)
    ax, az, pd = hm["ax"] * rf, hm["az"] * rf, hm["phidot"] * rf
    base, sd, _ = sd_table()
    rng = np.random.default_rng(rng_seed)            # same draws in every record (paired across records)
    out = np.zeros((draws, 4))                       # passive double, passive single, active-gross double, active-gross single
    for d in range(draws):
        pdict = draw_params(rng, base, sd, scale)
        pa = np.array([pdict[n] for n in P_NAMES])
        for j, (mode, sg, key) in enumerate(((0, 0, "double_vd0.5"), (0, 1, "single_vd0.5"), (1, 0, "double_eta0.85"), (1, 1, "single_eta0.85"))):
            if mode == 0:
                E, *_ = simulate_ocean(pa, ax, az, pd, DT, 0, picks[key], 0.0, 0.6, 1.0, np.zeros(4), 10 ** 7, sg)
            else:
                eta = 0.85 * (1 + scale * DEFAULT_REL_SD["eta"] * rng.standard_normal()) if d > 0 or scale > 0 else 0.85
                E, *_ = simulate_ocean(pa, ax, az, pd, DT, 1, 0.0, picks[key], 0.6, min(eta, 1.0), np.zeros(4), 10 ** 7, sg)
            out[d, j] = E / T
    return dict(Hs=Hs, Tp=Tp, seed=seed, P=out.tolist())


def analyse(runs, draws, aux_draws):
    states = sorted({(r["Hs"], r["Tp"]) for r in runs})
    P = {s: np.mean([np.array(r["P"]) for r in runs if (r["Hs"], r["Tp"]) == s], axis=0) for s in states}   # draws x 4
    res = {}
    names = {"H1 double beats single (passive)": lambda X, a: X[:, 0] - X[:, 1],
             "H2 double beats single (active, net)": lambda X, a: (X[:, 2] - a) - (X[:, 3] - a),
             "H3 active beats passive (double)": lambda X, a: (X[:, 2] - a) - X[:, 0],
             "H4 active beats passive (single)": lambda X, a: (X[:, 3] - a) - X[:, 1]}
    for name, f in names.items():
        med = np.array([np.median([f(P[s][d:d + 1], aux_draws[d])[0] for s in states]) for d in range(draws)])
        res[name] = dict(fraction_of_draws_median_diff_positive=float((med > 0).mean()),
                         median_diff_mW_p5_p50_p95=[float(x) * 1e3 for x in np.percentile(med, [5, 50, 95])])
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=200)
    ap.add_argument("--dev-seeds", type=int, default=2)
    ap.add_argument("--T", type=float, default=300.0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    meta = json.load(open("results/ocean_pilot.json"))["meta"]
    picks = meta["pick"]
    if a.selftest:
        # sd scale 0 -> every draw equals the campaign's own dev result for that record
        raw = json.load(open("results/ocean_raw_runs.json"))["dev"][0]
        r = job((raw["Hs"], raw["Tp"], raw["seed"], meta["T"], 2, 0.0, picks, 0))
        ref = [raw[f"double_P_vd0.5_R{picks['double_vd0.5']}"], raw[f"single_P_vd0.5_R{picks['single_vd0.5']}"],
               raw[f"double_A_eta0.85_c{picks['double_eta0.85']}"], raw[f"single_A_eta0.85_c{picks['single_eta0.85']}"]]
        ok = np.allclose(r["P"][0], ref, rtol=1e-9) and np.allclose(r["P"][1], ref, rtol=1e-9)
        print(f"[{'PASS' if ok else 'FAIL'}] uncertainty self-test: zero uncertainty reproduces the campaign exactly: {np.round(r['P'][0], 8).tolist()} vs {np.round(ref, 8).tolist()}")
        raise SystemExit(0 if ok else 1)
    t0 = time.time()
    states = [(h, t) for h in [0.5, 1.0, 1.5, 2.0, 3.0] for t in [3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0]
              if h / (9.81 * t ** 2 / (2 * np.pi)) <= 1 / 20]
    dev = list(range(101, 101 + a.dev_seeds))
    with pool() as pl:
        runs = pl.map(job, [(h, t, s, a.T, a.draws, 1.0, picks, 12345) for h, t in states for s in dev], chunksize=1)
    aux = AUX_W * np.clip(1 + AUX_REL_SD * np.random.default_rng(999).standard_normal(a.draws), 0.05, None)
    res = analyse(runs, a.draws, aux)
    base, sd, src = sd_table()
    out = dict(param_source=param_source(), uncertainty_source=src, sd_used={k: float(v) for k, v in sd.items()},
               aux_W=AUX_W, aux_rel_sd=AUX_REL_SD, draws=a.draws, dev_seeds=dev, T=a.T, frozen_settings=picks,
               label="ASSUMED-UNCERTAINTY" if any("assumed" in v for v in src.values()) else "MEASURED-UNCERTAINTY",
               results=res, minutes=round((time.time() - t0) / 60, 1))
    os.makedirs("results", exist_ok=True)
    json.dump(out, open("results/uncertainty.json", "w"), indent=1)
    json.dump(dict(runs=runs), open("results/uncertainty_raw.json", "w"))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axp = plt.subplots(figsize=(7, 3.6))
    names = list(res); fr = [res[n]["fraction_of_draws_median_diff_positive"] for n in names]
    axp.barh(range(len(names)), fr, color="#1f3b73"); axp.set_yticks(range(len(names)), names, fontsize=8)
    axp.set_xlim(0, 1); axp.axvline(0.5, color="k", lw=0.8)
    axp.set_xlabel("fraction of parameter draws where the statement holds")
    axp.set_title(f"SIMULATION uncertainty propagation ({out['label']}, {a.draws} draws, dev seeds)", fontsize=9)
    fig.tight_layout(); fig.savefig("results/uncertainty.png", dpi=150)
    print(json.dumps(out["results"], indent=1)); print(f"done {out['minutes']} min")
