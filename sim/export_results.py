"""
Collect EVERY result into one tidy database: one table per experiment, one row per run or per
sea state, units in the column names, plus a data dictionary and provenance (which file, which
code version, whether hardware numbers were measured or still placeholders).

Outputs:
  results/database/poseidon_results_database.xlsx   (one tab per table; Drive turns it into a Sheet)
  results/database/<table>.csv                      (same tables as CSV)
  Optional (Colab): push_to_google_sheet(...) writes the same tabs into a live Google Sheet.

Why tidy: any person or AI assistant can filter, pivot and test these tables without knowing
the code. Rule for anyone analysing: tables marked PLACEHOLDER are model predictions with
assumed hardware numbers, not measurements.
"""
import glob, hashlib, json, os, re, datetime as dt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
R = lambda *p: os.path.join(ROOT, *p)
VERSION = open(R("VERSION")).read().strip() if os.path.exists(R("VERSION")) else "unknown"
try:
    from sim import param_source
    PARAM_SOURCE = param_source()
except Exception as _e:                      # a broken params file must not be silently labelled "measured"
    PARAM_SOURCE = f"UNKNOWN (params file error: {_e})"


def _load(path):
    p = R(path)
    return json.load(open(p)) if os.path.exists(p) else None


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


# ------------------------------------------------------------------ tables
def ocean_runs():
    d = _load("results/ocean_raw_runs.json"); meta = (_load("results/ocean_pilot.json") or {}).get("meta", {})
    if not d:
        return None
    pick = meta.get("pick", {})
    pat = re.compile(r"^(double|single)_(P|A)_(vd|eta)([\d.]+)_(R|c)([\d.]+)$")
    rows = []
    for split in ("dev", "test"):
        for r in d[split]:
            for k, v in r.items():
                m = pat.match(k)
                if not m:
                    continue
                cfg, ia, pn, pv, sn, sv = m.groups()
                passive = ia == "P"
                frozen = (pick.get(f"{cfg}_vd{pv}") == float(sv)) if passive else (pick.get(f"{cfg}_eta{pv}") == float(sv))
                rows.append(dict(split=split, Hs_m=r["Hs"], Tp_s=r["Tp"], seed=r["seed"], config=cfg,
                                 interface="passive" if passive else "active",
                                 diode_drop_V=float(pv) if passive else None, converter_eff=float(pv) if not passive else None,
                                 load_R_ohm=float(sv) if passive else None, damping_c_Nms=float(sv) if not passive else None,
                                 mean_power_mW=v * 1e3,
                                 power_note="delivered to load" if passive else "gross bus power BEFORE subtracting controller power",
                                 inactive_emf_below_0p05V_pct=r.get(k + "_inactV", np.nan) * 100,
                                 no_output_pct=r.get(k + "_inactP", np.nan) * 100 if passive else None,
                                 max_abs_upper_arm_deg=float(np.degrees(r.get(f"{cfg}_maxang", np.nan))),
                                 frozen_setting=bool(frozen)))
    return pd.DataFrame(rows)


def ocean_states():
    d = _load("results/ocean_pilot.json")
    return pd.DataFrame(d["rows"]) if d else None


def hypotheses():
    d = _load("results/ocean_pilot.json")
    if not d:
        return None
    rows = []
    for k, v in d["hypotheses"].items():
        row = {"hypothesis": k}
        for kk, vv in v.items():
            if kk == "label":
                continue
            row[kk] = json.dumps(vv) if isinstance(vv, (list, tuple)) else vv
        rows.append(row)
    for k, v in d.get("sensitivity", {}).items():
        rows.append(dict(hypothesis="sensitivity: active beats passive, " + k, wins=v["states_active_wins"], n=v["of"], median_diff=v["median_diff_mW"]))
    return pd.DataFrame(rows)


def switching_states():
    d = _load("results/switching.json")
    if not d:
        return None
    rows = []
    for aux, v in d["by_aux"].items():
        for r in v["rows"]:
            rows.append(dict(controller_power=aux, threshold_V2=v["threshold_V2"], Hs_m=r["Hs"], Tp_s=r["Tp"],
                             always_passive_mW=r["passive_mW"], always_active_net_mW=r["active_mW"],
                             switching_net_mW=r["switching_mW"], oracle_mW=r["oracle_mW"]))
    return pd.DataFrame(rows)


def switching_runs():
    d = _load("results/switching_raw_runs.json")
    if not d:
        return None
    rows = []
    for r in d["runs"]:
        for aux in d["aux_W"]:
            for j, th in enumerate(d["thresholds_V2"]):
                rows.append(dict(split="dev" if r["seed"] < 900 else "test", Hs_m=r["Hs"], Tp_s=r["Tp"], seed=r["seed"],
                                 controller_power_mW=aux * 1e3, threshold_V2=th, switching_net_mW=r[f"sw_{aux}_{j}"] * 1e3,
                                 time_active_pct=r[f"fa_{aux}_{j}"] * 100, n_switches=r[f"ns_{aux}_{j}"],
                                 always_passive_mW=r["passive"] * 1e3, always_active_gross_mW=r["active_gross"] * 1e3))
    return pd.DataFrame(rows)


def freq_response():
    d = _load("results/freq_response.json")
    if not d:
        return None
    rows = []
    for cfg, b in d["bench"].items():
        for direction in ("up", "down"):
            for f, p in zip(d["freqs_hz"], b[f"{direction}_mW"]):
                rows.append(dict(test="bench harmonic shaking", config=cfg, sweep=direction, frequency_Hz=f, wave_period_s=None,
                                 excitation=f"{d['A_bench']} m/s^2", load_R_ohm=d["R"], mean_power_mW=p))
    for cfg in ("double", "single"):
        for T, p in zip(d["ocean"]["periods_s"], d["ocean"][f"{cfg}_mW"]):
            rows.append(dict(test="ocean regular waves", config=cfg, sweep=None, frequency_Hz=1 / T, wave_period_s=T,
                             excitation=f"H = {d['ocean']['H_m']} m", load_R_ohm=d["R"], mean_power_mW=p))
    return pd.DataFrame(rows)


def regime_runs():
    d = _load("results/regime_map.json")
    if not d:
        return None
    rows = []
    for r in d["runs"]:
        for cfg in ("double", "single"):
            rows.append(dict(rms_base_accel_ms2=r["rms"], seed=r["seed"], config=cfg, mean_power_mW=r[cfg],
                             inactive_emf_below_0p05V_pct=r[f"{cfg}_inactV"], max_abs_upper_arm_deg=r[f"{cfg}_maxdeg"]))
    return pd.DataFrame(rows)


def buoy_designs():
    d = _load("results/buoy_design.json")
    if not d:
        return None, None
    des = pd.DataFrame([{k: v for k, v in x.items() if k != "parts"} | {"parts": json.dumps(x["parts"])} for x in d["designs"]])
    des.insert(0, "design_index", range(len(des)))
    return des, pd.DataFrame(d["table"])


def rig_replay():
    d = _load("rig_setpoints/summary.json")
    return pd.DataFrame(d["states"]) if d else None


def field_sessions():
    rows = []
    for p in sorted(glob.glob(R("results", "field", "*.json"))):
        d = json.load(open(p))
        row = dict(file=os.path.basename(p), window_start_s=d["window_s"][0], window_end_s=d["window_s"][1])
        for sec in ("sea_state", "measured", "energy", "angles", "two_d_check"):
            for k, v in (d.get(sec) or {}).items():
                if not isinstance(v, (dict, list)):
                    row[f"{sec}.{k}"] = v
        hc = d.get("hydro_check") or {}
        for k in ("pitch_rms_pred_from_measured_spectrum_deg", "pitch_rms_measured_deg"):
            row[f"hydro_check.{k}"] = hc.get(k)
        rows.append(row)
    if rows:
        return pd.DataFrame(rows)
    return pd.DataFrame(columns=["file", "window_start_s", "window_end_s", "sea_state.Hs", "sea_state.Tp", "measured.pitch_rms_deg",
                                 "hydro_check.pitch_rms_pred_from_measured_spectrum_deg", "energy.measured_J", "energy.predicted_J",
                                 "energy.ratio_meas_over_pred", "angles.meas_rms_deg", "angles.pred_rms_deg"])


def uncertainty():
    d = _load("results/uncertainty.json")
    if not d:
        return None
    rows = [dict(statement=k, fraction_of_draws_true=v["fraction_of_draws_median_diff_positive"],
                 median_diff_mW_p5=v["median_diff_mW_p5_p50_p95"][0], median_diff_mW_p50=v["median_diff_mW_p5_p50_p95"][1],
                 median_diff_mW_p95=v["median_diff_mW_p5_p50_p95"][2], draws=d["draws"], label=d["label"]) for k, v in d["results"].items()]
    return pd.DataFrame(rows)


def rig_trials():
    p = R("results", "rig_trials_with_predictions.csv")
    if os.path.exists(p):
        return pd.read_csv(p)
    t = R("data", "rig_trials_TEMPLATE.csv")
    return pd.read_csv(t) if os.path.exists(t) else None


# ------------------------------------------------------------------ dictionary + provenance
DICTIONARY = [
    ("ALL", "split", "", "dev = used to tune settings; test = locked, used only for reported results"),
    ("ALL", "Hs_m", "m", "significant wave height of the sea state"),
    ("ALL", "Tp_s", "s", "peak wave period of the sea state"),
    ("ALL", "seed", "", "random-wave seed; same seed = identical waves for every configuration (paired design)"),
    ("ALL", "config", "", "double = elbow free; single = SAME hardware with the elbow pinned"),
    ("ALL", "interface", "", "passive = diode bridge + resistor; active = converter commanding torque -c*w"),
    ("ALL", "mean_power_mW", "mW", "average electrical power over the run (see power_note: passive is delivered, active is gross)"),
    ("ALL", "*_net_mW", "mW", "after subtracting the controller's own power (and sleep/switch costs for switching)"),
    ("ALL", "inactive_emf_below_0p05V_pct", "%", "time the generator voltage was below 0.05 V (the 2026 'inactive time' rule)"),
    ("ALL", "no_output_pct", "%", "time nothing reached the load (diode bridge not conducting)"),
    ("ALL", "max_abs_upper_arm_deg", "deg", "largest upper-arm angle from vertical; > 180 means full rotations (whirling)"),
    ("ocean_runs", "frozen_setting", "", "True = the one resistor/damping chosen on dev seeds and used for all reported results"),
    ("ocean_runs", "load_R_ohm / damping_c_Nms", "ohm / N m s", "passive load resistor / active damping setting"),
    ("switching_*", "oracle_mW", "mW", "best fixed choice per record picked with hindsight: an upper bound, not achievable"),
    ("switching_*", "threshold_V2", "V^2", "switch-on threshold on the moving average of generator voltage squared"),
    ("hypotheses", "wilcoxon_p_holm", "", "paired Wilcoxon p-value after Holm correction for the 5 hypotheses"),
    ("hypotheses", "ci95_median_diff", "mW or pp", "bootstrap 95% CI of the median paired difference"),
    ("hypotheses", "geo_mean_ratio", "", "geometric mean of first/second (e.g. double/single); < 1 means the second was higher"),
    ("freq_response", "sweep", "", "up / down: nonlinear systems can give different answers depending on sweep direction"),
    ("regime_runs", "rms_base_accel_ms2", "m/s^2", "strength of broadband shaking (bench)"),
    ("buoy_design_states", "design", "", "index into buoy_designs (55-gal drum variants)"),
    ("field_sessions", "energy.ratio_meas_over_pred", "", "measured / model-predicted energy for the same measured motion (1 = perfect)"),
    ("rig_trials", "E_meas_J / E_sim_J", "J", "measured energy / simulated energy for each rig trial"),
    ("uncertainty", "fraction_of_draws_true", "", "share of hardware-parameter draws (measurement error) in which the statement still holds; dev seeds only"),
    ("uncertainty", "label", "", "MEASURED-UNCERTAINTY = sd from rig_params.json; ASSUMED-UNCERTAINTY = stated default sd used for some parameters"),
]


def build():
    des, des_states = buoy_designs()
    tables = {
        "ocean_runs": ocean_runs(), "ocean_states": ocean_states(), "hypotheses": hypotheses(),
        "switching_states": switching_states(), "switching_runs": switching_runs(),
        "freq_response": freq_response(), "regime_runs": regime_runs(),
        "buoy_designs": des, "buoy_design_states": des_states, "rig_replay": rig_replay(),
        "field_sessions": field_sessions(), "rig_trials": rig_trials(), "uncertainty": uncertainty(),
    }
    tables = {k: v for k, v in tables.items() if v is not None}
    for k, v in tables.items():
        measured = k in ("field_sessions", "rig_trials")
        v.insert(0, "data_type", "MEASURED" if measured else f"SIMULATION, hardware numbers {PARAM_SOURCE}")
    prov = []
    for f in sorted(glob.glob(R("results", "*.json"))) + [R("rig_setpoints", "summary.json")]:
        if os.path.exists(f):
            name = os.path.relpath(f, ROOT)
            status = "SUPERSEDED" if any(s in name for s in ("v0_", "v1_", "test_summary", "intracycle", "reactive", "robustness", "frozen_config")) else "current"
            prov.append(dict(file=name, sha256_16=_sha(f), modified=dt.datetime.fromtimestamp(os.path.getmtime(f)).isoformat(timespec="seconds"), status=status))
    readme = pd.DataFrame({"item": [
        "What this is", "Exported", "Code version", "Hardware parameters", "How to read it", "Rule for analysis",
        "Superseded results", "Reproduce", "AI disclosure"], "value": [
        "All Poseidon Control results in tidy tables: one tab per experiment, one row per run or sea state.",
        dt.datetime.now().isoformat(timespec="seconds"), VERSION, PARAM_SOURCE,
        "Start with ocean_states and hypotheses; drill into ocean_runs for every individual run. data_dictionary explains every column.",
        "Report results from split = test only. Compare configurations only on the same seed (paired). SIMULATION rows are predictions, not measurements.",
        "The bench-only pilot from Nov 19-22 is listed in provenance as SUPERSEDED and not included as tables.",
        "Colab notebook 'Poseidon_Colab.ipynb' or: python3 run_all.py, then python3 export_results.py",
        "Code and simulations AI-assisted (Claude); see the AI Use Log. Interpretation and conclusions belong to the students."]})
    out = {"00_README": readme, "data_dictionary": pd.DataFrame(DICTIONARY, columns=["table", "column", "unit", "meaning"])}
    out.update(tables)
    rv = _load("results/scientist_review.json")
    if rv:
        for k, recs in rv.items():
            out["review_" + k.replace("00_review_", "")[:24]] = pd.DataFrame(recs)
        readme.loc[len(readme)] = ["Scientist review", "Tabs starting 'review_' hold independent AI checks of these data (science_review.py): checks and patterns, not conclusions."]
    out["provenance"] = pd.DataFrame(prov)
    return out


def save(tables, folder=R("results", "database")):
    os.makedirs(folder, exist_ok=True)
    xl = os.path.join(folder, "poseidon_results_database.xlsx")
    with pd.ExcelWriter(xl, engine="openpyxl") as w:
        for name, df in tables.items():
            df.to_excel(w, sheet_name=name[:31], index=False)
            ws = w.sheets[name[:31]]
            ws.freeze_panes = "A2"
            for col in ws.columns:
                width = min(60, max(10, max(len(str(c.value)) if c.value is not None else 0 for c in col[:200]) + 2))
                ws.column_dimensions[col[0].column_letter].width = width
    for name, df in tables.items():
        df.to_csv(os.path.join(folder, f"{name}.csv"), index=False)
    return xl


def push_to_google_sheet(tables, title="Poseidon Results Database", folder_id=None):
    """Colab only: writes every table to a live Google Sheet (creates it if missing)."""
    import gspread
    from google.auth import default
    from google.colab import auth
    auth.authenticate_user()
    creds, _ = default()
    gc = gspread.authorize(creds)
    try:
        sh = gc.open(title)
    except gspread.SpreadsheetNotFound:
        sh = gc.create(title, folder_id=folder_id)
    existing = {ws.title: ws for ws in sh.worksheets()}
    for name, df in tables.items():
        df = df.astype(object).where(pd.notna(df), "")
        values = [list(map(str, df.columns))] + [[(v.item() if hasattr(v, "item") else v) for v in row] for row in df.values.tolist()]
        ws = existing.get(name) or sh.add_worksheet(title=name, rows=len(values) + 1, cols=max(1, len(df.columns)))
        ws.clear()
        ws.resize(rows=len(values) + 1, cols=max(1, len(df.columns)))
        for i in range(0, len(values), 5000):
            ws.update(range_name=f"A{i + 1}", values=values[i:i + 5000])
    if "Sheet1" in existing and len(sh.worksheets()) > 1:
        sh.del_worksheet(existing["Sheet1"])
    return sh.url


if __name__ == "__main__":
    t = build()
    path = save(t)
    for k, v in t.items():
        print(f"{k:22s} {len(v):6d} rows x {len(v.columns):2d} cols")
    print("saved", path)
