# POSEIDON CONTROL simulation repo

**Read AGENT_BRIEF.md first: it is the full operating procedure (rules, run procedure, run menu, stats standards, report format).**

ISEF 2027 continuation project. The students own the science; you help write, run and explain code.
Every change must keep `python3 run_all.py --quick` passing (all [PASS]). Run it before reporting any result.

## Code map
- sim.py: pendulum + generator parameters and bench model. default_params() loads measured values from
  data/rig_params.json automatically (template: data/rig_params_TEMPLATE.json); param_source() reports it.
- hydro.py: buoy hydrodynamics (Capytaine BEM, cached in data/bem_cache). buoy_params(lid=, rho=).
- sea.py: JONSWAP / two-peak / NOAA spectra, random-phase wave records, hinge kinematics.
- ocean_sim.py: pendulum inside the moving buoy. mode 0 passive bridge+R, mode 1 active c*w;
  single=1 pins the elbow (fair single-pendulum control). Returns E, max angle, log, inactive fractions.
- switching.py: net-energy-aware switching interface (sleep in passive, wake active when it pays).
- stats_tools.py: paired tests (Wilcoxon, paired t, sign), Holm correction, bootstrap CIs, Lin's CCC.
- Campaigns: run_plan.py (orchestrator), uncertainty.py, ocean_campaign.py, switching_campaign.py, freq_response.py, regime_map.py, buoy_design.py.
- Hardware/field: rig_replay.py (motor setpoints), validate_rig.py (sim vs rig), field_analysis.py
  (logger CSV -> sea state, hull check, pendulum check), firmware/poseidon_logger, site_annual.py.
- Tests: tests.py, tests_ocean.py, tests_switching.py, tests_params.py, validate_rig.py --selftest, field_analysis.py --selftest, uncertainty.py --selftest (42 checks).
- Data: export_results.py builds results/database (xlsx + CSV, one tidy table per experiment) and pushes it
  to the Google Sheet 'Poseidon Results Database' from Colab (Poseidon_Colab.ipynb). Add new result
  files to export_results.py with a data-dictionary entry.
- parallel.py: worker pool (POSEIDON_WORKERS env var, spawn).
- Docs: METHODS_OCEAN.md, FINDINGS_AND_2026_CLAIMS_AUDIT.md, FIELD_TEST_GUIDE.md.

## Rules
- Tune on DEV seeds (101-105) only; report on locked TEST seeds (901+). Never peek.
- Big runs: use run_plan.py (FINAL_RUN_PLAN.md explains the sizes). Run the final stage once, after rig_params.json exists.
- Same waves through every arm of a comparison (paired). Use stats_tools, not Welch's t-test.
- Exclude seas steeper than Hs/Lp = 1/20 (ocean) or 1/15 (bay); say so.
- Keep superseded results (never delete raw results); mark them superseded in the file name.
- Every result file records parameters and seeds. Use multiprocessing "spawn" (fork can deadlock after BLAS work).
- Prefer small, readable functions with comments a high-school student can follow.
- After each change, explain in plain words what changed and why, so the students can defend it.
- Remind the students to add a row to the AI Use Log after each session.
- Do NOT write the research plan, abstract, poster, paper text, or citations (ISEF rule).
