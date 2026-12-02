"""
Ocean pilot campaign: passive vs active interface for a double pendulum inside a
1 m sensor buoy, across 30 full-scale sea states (JONSWAP).
Design is fixed across all seas (one resistor, one damping setting), chosen on DEV seeds,
then evaluated on separate TEST seeds (no peeking). Output: results/ocean_*.json/.csv
"""
import json, os, time
import numpy as np
from parallel import pool
from sim import default_params
from hydro import buoy_params, natural_periods
from sea import jonswap, components, hinge_motion
from ocean_sim import simulate_ocean


def boot_median(d, n=10000, seed=0):
    rng = np.random.default_rng(seed)
    bs = np.median(rng.choice(d, size=(n, len(d)), replace=True), axis=1)
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

DT = 1e-3
T = 300.0
RAMP = 10.0
HS = [0.5, 1.0, 1.5, 2.0, 3.0]
TP = [3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0]
MAX_STEEP = 1 / 20      # Hs / deep-water peak wavelength; steeper seas break and violate linear theory
AUX_SWEEP = [0.1e-3, 0.3e-3, 1.0e-3, 3.0e-3]
RS = [2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 128.0]
CS = [0.01, 0.02, 0.04, 0.08, 0.16]
ETAS = [0.85, 0.70]
P_AUX = 0.3e-3          # W, active controller + sensing (placeholder; measure with PPK2)
IMAX = 0.6
DEV_SEEDS = [101, 102]
TEST_SEEDS = [901, 902, 903]
BP = buoy_params()


def motion(Hs, Tp, seed, T=T):
    wc, a, ph = components(lambda w: jonswap(w, Hs, Tp), seed=seed)
    hm = hinge_motion(BP, wc, a, ph, T, DT)
    ramp = np.clip(hm["t"] / RAMP, 0, 1)
    return hm["ax"] * ramp, hm["az"] * ramp, hm["phidot"] * ramp


CONFIGS = {"double": 0, "single": 1}


def job(args):
    Hs, Tp, seed, T = args
    ax, az, pdot = motion(Hs, Tp, seed, T)
    out = {"Hs": Hs, "Tp": Tp, "seed": seed}
    y0 = np.zeros(4)
    for cname, sg in CONFIGS.items():
        vds = (0.5, 0.3) if cname == "double" else (0.5,)
        for vd in vds:
            p, _ = default_params(Vd=vd)
            for R in RS:
                E, mx, _, iv, ip = simulate_ocean(p, ax, az, pdot, DT, 0, R, 0.0, IMAX, 1.0, y0, 10 ** 7, sg)
                out[f"{cname}_P_vd{vd}_R{R}"] = E / T
                out[f"{cname}_P_vd{vd}_R{R}_inactV"] = iv
                out[f"{cname}_P_vd{vd}_R{R}_inactP"] = ip
                out[f"{cname}_maxang"] = max(out.get(f"{cname}_maxang", 0.0), mx)
        p, _ = default_params()
        for eta in ETAS:
            for c in CS:
                E, mx, _, iv, ip = simulate_ocean(p, ax, az, pdot, DT, 1, 0.0, c, IMAX, eta, y0, 10 ** 7, sg)
                out[f"{cname}_A_eta{eta}_c{c}"] = E / T          # gross bus power (controller cost subtracted later)
                out[f"{cname}_A_eta{eta}_c{c}_inactV"] = iv
                out[f"{cname}_maxang"] = max(out[f"{cname}_maxang"], mx)
    return out


def steep(Hs, Tp):
    return Hs / (9.81 * Tp ** 2 / (2 * np.pi))


def robust_pick(runs, keys, sub=0.0):
    """Choose the setting that maximises the MEAN NORMALISED power across sea states
    (each state's power divided by the best candidate in that state), so one energetic
    sea state cannot dominate the choice."""
    score = {k: 0.0 for k in keys}
    for r in runs:
        vals = {k: r[k] - sub for k in keys}
        best = max(vals.values())
        if best <= 0:
            continue
        for k in keys:
            score[k] += vals[k] / best
    return max(keys, key=lambda k: score[k]), score


if __name__ == "__main__":
    import argparse, csv
    from stats_tools import paired_compare, holm
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-seeds", type=int, default=3, help="number of locked test seeds per sea state")
    ap.add_argument("--T", type=float, default=T, help="seconds per run")
    ap.add_argument("--dev-seeds", type=int, default=2, help="number of development (tuning) seeds per sea state")
    args = ap.parse_args()
    T = args.T
    TEST_SEEDS = list(range(901, 901 + args.test_seeds))
    DEV_SEEDS = list(range(101, 101 + args.dev_seeds))
    t0 = time.time()
    states = [(h, t) for h in HS for t in TP if steep(h, t) <= MAX_STEEP]
    excluded = [(h, t) for h in HS for t in TP if steep(h, t) > MAX_STEEP]
    print(len(states), "valid sea states; excluded (too steep):", excluded, flush=True)
    with pool() as pl:
        dev = pl.map(job, [(h, t, s, T) for h, t in states for s in DEV_SEEDS], chunksize=1)
    pick = {}
    for cname in CONFIGS:
        for vd in ((0.5, 0.3) if cname == "double" else (0.5,)):
            pick[f"{cname}_vd{vd}"] = float(robust_pick(dev, [f"{cname}_P_vd{vd}_R{R}" for R in RS])[0].split("_R")[1])
        for eta in ETAS:
            pick[f"{cname}_eta{eta}"] = float(robust_pick(dev, [f"{cname}_A_eta{eta}_c{c}" for c in CS], P_AUX)[0].split("_c")[1])
    print("frozen design (chosen on DEV seeds only):", pick, f"{time.time()-t0:.0f}s", flush=True)
    with pool() as pl:
        test = pl.map(job, [(h, t, s, T) for h, t in states for s in TEST_SEEDS], chunksize=1)
    os.makedirs("results", exist_ok=True)
    json.dump(dict(dev=dev, test=test), open("results/ocean_raw_runs.json", "w"))
    KP = lambda cn, vd=0.5: f"{cn}_P_vd{vd}_R{pick[f'{cn}_vd{vd}']}"
    KA = lambda cn, eta=0.85: f"{cn}_A_eta{eta}_c{pick[f'{cn}_eta{eta}']}"
    rows = []
    for h, t in states:
        rs = [r for r in test if r["Hs"] == h and r["Tp"] == t]
        mean = lambda k: float(np.mean([r[k] for r in rs]))
        row = dict(Hs=h, Tp=t, steepness=round(steep(h, t), 4))
        for cn in CONFIGS:
            row[f"{cn}_passive_mW"] = mean(KP(cn)) * 1e3
            row[f"{cn}_passive_inactive_V_pct"] = mean(KP(cn) + "_inactV") * 100
            row[f"{cn}_passive_no_output_pct"] = mean(KP(cn) + "_inactP") * 100
            for eta in ETAS:
                g = mean(KA(cn, eta))
                row[f"{cn}_active_net_eta{eta}_mW"] = (g - P_AUX) * 1e3
                row[f"{cn}_breakeven_aux_eta{eta}_mW"] = (g - mean(KP(cn))) * 1e3
            row[f"{cn}_active_inactive_V_pct"] = mean(KA(cn) + "_inactV") * 100
            row[f"{cn}_max_abs_upper_arm_deg"] = float(np.degrees(max(r[f"{cn}_maxang"] for r in rs)))
        row["double_lowdrop_passive_mW"] = mean(KP("double", 0.3)) * 1e3
        rows.append(row)
    # ---- primary hypotheses: state-level paired comparisons (seeds averaged), Holm-corrected ----
    def per_state(fn):
        return np.array([np.mean([fn(r) for r in test if (r["Hs"], r["Tp"]) == st]) for st in states])
    H = {
        "H1 double vs single, passive (2026 claim, now in a real buoy)": (per_state(lambda r: r[KP("double")]), per_state(lambda r: r[KP("single")])),
        "H2 double vs single, active (0.3 mW controller)": (per_state(lambda r: r[KA("double")] - P_AUX), per_state(lambda r: r[KA("single")] - P_AUX)),
        "H3 active vs passive, double pendulum": (per_state(lambda r: r[KA("double")] - P_AUX), per_state(lambda r: r[KP("double")])),
        "H4 active vs passive, single pendulum": (per_state(lambda r: r[KA("single")] - P_AUX), per_state(lambda r: r[KP("single")])),
        "H5 inactive time (EMF<0.05 V), double vs single, passive [lower is better: single - double]": (per_state(lambda r: r[KP("single") + "_inactV"]), per_state(lambda r: r[KP("double") + "_inactV"])),
    }
    summ = {k: paired_compare(a * (1e3 if not k.startswith("H5") else 100), b * (1e3 if not k.startswith("H5") else 100), k) for k, (a, b) in H.items()}
    adj = holm([v["wilcoxon_p"] for v in summ.values()])
    for (k, v), pa in zip(summ.items(), adj):
        v["wilcoxon_p_holm"] = pa
    sens = {}
    for cn in CONFIGS:
        for eta in ETAS:
            for aux in AUX_SWEEP:
                d = per_state(lambda r: r[KA(cn, eta)] - aux - r[KP(cn)])
                sens[f"{cn}_eta{eta}_aux{aux*1e3:g}mW"] = dict(states_active_wins=int((d > 0).sum()), of=len(states),
                                                              median_diff_mW=float(np.median(d) * 1e3))
    from sim import param_source
    meta = dict(param_source=param_source(), buoy=BP, natural_periods_s={k: float(v) for k, v in natural_periods(BP, np.linspace(0.5, 6, 60)).items()},
                T=T, dt=DT, P_AUX_mW=P_AUX * 1e3, aux_sweep_mW=[a * 1e3 for a in AUX_SWEEP], max_steepness=MAX_STEEP,
                excluded_states=excluded, pick=pick, pick_rule="max mean normalised power on DEV seeds",
                dev_seeds=DEV_SEEDS, test_seeds=TEST_SEEDS, single_definition="same hardware, elbow joint pinned",
                units="H1-H4 in mW (positive = first arm better); H5 in percentage points")
    json.dump(dict(meta=meta, hypotheses=summ, sensitivity=sens, rows=rows), open("results/ocean_pilot.json", "w"), indent=1, default=float)
    with open("results/ocean_pilot.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader()
        w.writerows([{k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()} for r in rows])
    print(json.dumps(summ, indent=1, default=float))
    print(json.dumps(sens, indent=1))
    print(f"done {time.time()-t0:.0f}s")
