# POSEIDON CONTROL pilot simulator

AI-generated (Claude, Nov 2026). Cite on Form 2A. Parameters are PLACEHOLDERS:
edit default_params() in sim.py with your measured values, then re-run.

    pip install numpy scipy numba
    python3 tests.py              # physics + numerics verification (~2 min)
    python3 experiments.py        # passive map, MPPT/threshold/COAST-lite/oracle, robustness (~10 min)
    python3 intracycle.py         # within-swing switching
    python3 reactive.py           # active converter (current-controlled damping/stiffness)
    python3 reactive_sensitivity.py  # break-even vs converter efficiency, controller power, diode drop

results/ holds the JSON/NPZ outputs from the run reported in the doc.
*_log.txt are the console logs of that run.

## Ocean mode (2027 continuation)
See METHODS_OCEAN.md (methods, assumptions, verification, how to reproduce) and
FINDINGS_AND_2026_CLAIMS_AUDIT.md (what the results show; what judges will probe).
    pip install -r requirements.txt && python3 run_all.py
Judge visualizer: visualizer/poseidon_ocean_visualizer.html (offline, any browser).
Rig data go in data/rig_trials.csv (template: data/rig_trials_TEMPLATE.csv). Never type in
numbers that were not measured.

## Google Colab + results database (v6)
Open Poseidon_Colab.ipynb in Colab (from the Drive folder): it installs everything, runs the checks,
runs the experiments you tick, backs results up to Drive after each one, and writes all results to the
Google Sheet "Poseidon Results Database" (export_results.py; tidy tables + data dictionary + provenance).
Set POSEIDON_WORKERS to control CPU cores (default: all).
