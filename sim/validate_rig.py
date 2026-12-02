"""
Simulation-vs-rig validation. Two steps:

1) PREDICT: for every rig trial, feed the MEASURED motion of the rig (motion log CSV with
   columns t_s, x_m, z_m, tilt_rad from encoders/IMU) into the same model, with the measured
   load resistor, and get the predicted energy.   ->  E_sim_J
2) COMPARE predicted vs measured energy with agreement statistics. R^2 alone (used in 2026)
   only shows correlation: a model that is always 2x too high can still have R^2 = 1.
   We report slope/intercept with CIs, Lin's concordance (CCC), NRMSE and Bland-Altman limits.

Input: data/rig_trials.csv  (template in data/rig_trials_TEMPLATE.csv)
   trial_id, date, config(single|double), interface(passive|active), R_ohm, c_Nms, eta,
   motion_log (path to CSV), E_meas_J, notes
Usage:
   python3 validate_rig.py data/rig_trials.csv
   python3 validate_rig.py --selftest      # checks the statistics on SYNTHETIC numbers only
"""
import sys, os, json, numpy as np
from scipy import stats
from scipy.signal import savgol_filter
from stats_tools import lins_ccc, boot_ci

DT = 1e-3


def motion_to_inputs(path, dt=DT):
    """Resample a measured motion log onto the dt/2 grid and differentiate with a
    Savitzky-Golay filter (differentiating raw encoder data amplifies noise)."""
    d = np.genfromtxt(path, delimiter=",", names=True)
    t = d["t_s"] - d["t_s"][0]
    tt = np.arange(int(2 * t[-1] / dt) + 1) * dt / 2
    x, z, th = (np.interp(tt, t, d[k]) for k in ("x_m", "z_m", "tilt_rad"))
    h = dt / 2
    win = int(0.05 / h) | 1                       # 50 ms window
    ax = savgol_filter(x, win, 3, deriv=2, delta=h)
    az = savgol_filter(z, win, 3, deriv=2, delta=h)
    phid = savgol_filter(th, win, 3, deriv=1, delta=h)
    return ax, az, phid


def predict(row):
    from sim import default_params
    from ocean_sim import simulate_ocean
    p, _ = default_params()
    ax, az, phid = motion_to_inputs(row["motion_log"])
    mode = 0 if row["interface"] == "passive" else 1
    E, *_ = simulate_ocean(p, ax, az, phid, DT, mode, float(row["R_ohm"] or 0), float(row["c_Nms"] or 0), 0.6,
                           float(row["eta"] or 1), np.zeros(4), 10 ** 7, 1 if row["config"] == "single" else 0)
    return E


def agreement(sim, meas):
    sim, meas = np.asarray(sim, float), np.asarray(meas, float)
    lr = stats.linregress(sim, meas)
    tq = stats.t.ppf(0.975, len(sim) - 2)
    diff = meas - sim
    sd = diff.std(ddof=1)
    return dict(n=len(sim), slope=lr.slope, slope_ci95=(lr.slope - tq * lr.stderr, lr.slope + tq * lr.stderr),
                intercept=lr.intercept, intercept_ci95=(lr.intercept - tq * lr.intercept_stderr, lr.intercept + tq * lr.intercept_stderr),
                r2=lr.rvalue ** 2, lins_ccc=lins_ccc(sim, meas),
                nrmse_pct=float(np.sqrt(np.mean(diff ** 2)) / meas.mean() * 100),
                bland_altman_bias=float(diff.mean()), bland_altman_loa95=(float(diff.mean() - 1.96 * sd), float(diff.mean() + 1.96 * sd)),
                mean_ratio_meas_over_sim=float(np.mean(meas / sim)), ratio_ci95=boot_ci(meas / sim, np.mean))


def plot(sim, meas, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    lim = [0, max(max(sim), max(meas)) * 1.05]
    ax[0].plot(lim, lim, "k:", label="1:1"); ax[0].scatter(sim, meas, s=14)
    ax[0].set_xlabel("simulated energy (J)"); ax[0].set_ylabel("measured energy (J)"); ax[0].legend()
    m, d = (np.array(sim) + np.array(meas)) / 2, np.array(meas) - np.array(sim)
    ax[1].scatter(m, d, s=14); b, s = d.mean(), d.std(ddof=1)
    for y, ls in ((b, "-"), (b - 1.96 * s, "--"), (b + 1.96 * s, "--")):
        ax[1].axhline(y, ls=ls, color="r")
    ax[1].set_xlabel("mean of sim and measured (J)"); ax[1].set_ylabel("measured - sim (J)"); ax[1].set_title("Bland-Altman")
    fig.tight_layout(); fig.savefig(out, dpi=150)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        rng = np.random.default_rng(1)                 # SYNTHETIC numbers: never report these
        s = rng.uniform(1, 15, 40); m = 0.8 * s + rng.normal(0, 0.3, 40)
        a = agreement(s, m)
        ok = abs(a["slope"] - 0.8) < 0.05 and a["r2"] > 0.95 and a["lins_ccc"] < a["r2"]
        print("[PASS]" if ok else "[FAIL]", "self-test: a model 20% too high keeps R^2 ~", round(a["r2"], 3),
              "but CCC drops to", round(a["lins_ccc"], 3), "and slope =", round(a["slope"], 3))
        sys.exit(0)
    import csv
    rows = list(csv.DictReader(open(sys.argv[1])))
    if not rows:
        sys.exit("no trials yet: fill data/rig_trials.csv from real rig runs")
    for r in rows:
        if not r.get("E_sim_J"):
            r["E_sim_J"] = predict(r)
    sim = [float(r["E_sim_J"]) for r in rows]; meas = [float(r["E_meas_J"]) for r in rows]
    res = {"all": agreement(sim, meas)}
    for cfg in ("single", "double"):
        sub = [r for r in rows if r["config"] == cfg]
        if len(sub) >= 5:
            res[cfg] = agreement([float(r["E_sim_J"]) for r in sub], [float(r["E_meas_J"]) for r in sub])
    os.makedirs("results", exist_ok=True)
    json.dump(res, open("results/rig_validation.json", "w"), indent=1, default=float)
    with open("results/rig_trials_with_predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    plot(sim, meas, "results/rig_validation.png")
    print(json.dumps(res, indent=1, default=float))
