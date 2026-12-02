"""
Annual energy at a REAL site, replacing the 2026 scale-up claims with a defensible number.

Method (standard in wave energy, e.g. IEC TS 62600-100 style): take a year of hourly buoy data
(significant height WVHT, dominant period DPD), count how often each (Hs, Tp) bin occurs, and
weight the simulated mean power in each bin by its occurrence:
      annual energy = sum_bins  P(bin) * hours(bin)
Hours in bins the campaign did not simulate (too steep, calm, or outside the grid) are reported
separately, never guessed.

Get data (from a browser): https://www.ndbc.noaa.gov/  -> station 44014 (Virginia Beach, 64 nm E)
or 44099/44093 (Cape Henry), "Historical data" -> "Standard meteorological data" -> pick a year,
save the .txt (or .txt.gz). Then:
   python3 site_annual.py data/44014h2024.txt.gz
"""
import sys, json, gzip, numpy as np

if __name__ == "__main__":
    path = sys.argv[1]
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f:
        head = f.readline().replace("#", "").split()
        f.readline()                                   # units line
        data = np.genfromtxt(f)
    hs = data[:, head.index("WVHT")]; tp = data[:, head.index("DPD")]
    ok = (hs < 90) & (tp < 90)                         # NDBC uses 99 / 99.0 for missing
    hs, tp = hs[ok], tp[ok]
    hours_per_rec = 8766.0 / len(hs)                   # spread over one year whatever the logging rate
    res = json.load(open("results/ocean_pilot.json"))
    rows = res["rows"]
    HS = np.array(sorted({r["Hs"] for r in rows})); TP = np.array(sorted({r["Tp"] for r in rows}))
    table = {(r["Hs"], r["Tp"]): r for r in rows}
    # nearest-bin assignment (bins = simulated grid points)
    ih = np.abs(hs[:, None] - HS[None, :]).argmin(1); it = np.abs(tp[:, None] - TP[None, :]).argmin(1)
    calm = hs < HS[0] / 2
    keys = ["single_passive_mW", "double_passive_mW", "single_active_net_eta0.85_mW", "double_active_net_eta0.85_mW"]
    E = {k: 0.0 for k in keys}; covered = 0.0; unsim = {}
    for j in range(len(hs)):
        if calm[j]:
            continue
        key = (float(HS[ih[j]]), float(TP[it[j]]))
        if key not in table:
            unsim[str(key)] = unsim.get(str(key), 0) + hours_per_rec
            continue
        covered += hours_per_rec
        for k in keys:
            E[k] += table[key][k] * 1e-3 * hours_per_rec      # W * h = Wh
    out = dict(source=path, records=int(len(hs)), hours_calm=float(calm.sum() * hours_per_rec),
               hours_simulated_bins=covered, hours_not_simulated=unsim,
               annual_energy_Wh={k.replace("_mW", ""): round(v, 2) for k, v in E.items()},
               mean_power_mW={k.replace("_mW", ""): round(v / 8766 * 1e3, 3) for k, v in E.items()},
               note="Nearest-bin method; calm hours (Hs < half the smallest simulated Hs) counted as zero output.")
    json.dump(out, open("results/site_annual.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
