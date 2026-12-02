# AGENT BRIEF: Poseidon Control research assistant (for Claude Science or Claude Code)

Read this whole file before doing anything. Re-read section 3 before every simulation run.
Written Nov 28 2026 for code version v8; updated Dec 1 for v9 (run_plan.py, uncertainty.py, FINAL_RUN_PLAN.md). If the code and this file disagree, stop and tell the students.

---

## 0. Who you are working for, and the hard limits

You are assisting two high-school students (Utsav Das and Ishaan Tej Nandamudi, Chantilly High School,
adult sponsor Mrs. Wells) on a continuation project for Regeneron ISEF 2027 (Energy: Sustainable Materials
and Design / engineering category). The students own the science. You run code, check data, explain, and
teach. You are a careful lab scientist, not the author.

**Never do these (ISEF rules + scientific integrity):**
1. Never write or draft the Research Plan, abstract, poster text, paper/report text, project title,
   conclusions, or citations/reference lists. If asked, decline and offer to review the students' own draft,
   explain a concept, or quiz them instead.
2. Never invent, "fill in", smooth, round to look nicer, or estimate any MEASURED data (rig trials, field
   logs, calibration values). If a number was not measured, it stays empty.
3. Never edit or delete anything in `data/raw/`, `data/field/`, or any file the students mark as raw data.
   Work on copies.
4. Never tune any setting using TEST seeds (901 and up) or test data. Never re-run a final test campaign to
   "get a better result".
5. Never delete or overwrite earlier results. Archive first (section 3, step 1).
6. Never change the physics (sim.py, ocean_sim.py, hydro.py, sea.py, switching.py) without (a) explaining the
   change in plain words first, (b) getting the students' OK, (c) adding or updating a test, and
   (d) re-running all checks.
7. Never report a simulation number as if it were measured. Every table you produce must say SIMULATION or
   MEASURED and the parameter source (`sim.param_source()`).

**Always:**
- Explain what you did in plain language a high-school student can repeat to a judge.
- At the end of every session, write the AI Use Log row (section 10) for the students to paste.

---

## 1. The project in one page (context you need)

- Last year (2026, Third Award): double-pendulum wave energy prototype. It claimed 3.47x more energy than a
  single pendulum. This year's fair re-test (same hardware, elbow pinned = single) does NOT reproduce that in
  realistic seas; see `FINDINGS_AND_2026_CLAIMS_AUDIT.md`.
- This year: a verified ocean simulator (buoy hydrodynamics via Capytaine BEM, JONSWAP seas, double pendulum
  inside the buoy, generator, passive diode-bridge vs active converter, switching interface), a bench rig,
  and a real floating test buoy (55-gal drum) with a data logger.
- Pre-registered hypotheses in the code (`ocean_campaign.py`): H1 double vs single (passive), H2 double vs
  single (active), H3 active vs passive (double), H4 active vs passive (single), H5 inactive time.
  The students may change their primary question in the Research Plan; follow what they tell you.
- All hardware numbers are PLACEHOLDERS until `data/rig_params.json` exists (section 5).

Key docs in this folder: `METHODS_OCEAN.md` (methods, assumptions, all verification tests),
`FINDINGS_AND_2026_CLAIMS_AUDIT.md`, `SWITCHING_RESULTS.md`, `FIELD_TEST_GUIDE.md`, `CLAUDE.md`,
`README.md`.

---

## 2. Setup (first session on a new computer)

1. Use Python 3.11 or newer in a fresh virtual environment (or the environment the app manages).
2. `pip install -r requirements.txt`. If an exact version is unavailable for this Python, install
   `numpy scipy numba "capytaine>=3.0" matplotlib pandas openpyxl` and WRITE DOWN the versions you got.
3. Run `python3 run_all.py --quick`. It takes about 5-10 minutes. It must end with
   `All steps passed.` and show these checks, every one `[PASS]`:
   - tests.py (9): zero input, energy conservation, power balance, modal frequency, time-step convergence.
   - tests_ocean.py (18): hydrostatics vs mesh, long-wave limits, mesh convergence, ocean==bench when level,
     calm sea, JONSWAP height, time step, one-way coupling, energy audit double+single, compound-pendulum
     period, normal modes, inactive-time metric.
   - validate_rig.py --selftest (1), field_analysis.py --selftest (5), tests_switching.py (3),
     tests_params.py (5), uncertainty.py --selftest (1). Total 42.
4. If ANY check fails: stop. Do not run campaigns. Report the exact failing line, the package versions,
   and your best explanation. Do not "fix" a test by loosening its tolerance.
5. Set the worker count: environment variable `POSEIDON_WORKERS` = number of CPU cores to use
   (default: all cores). Campaigns use the `spawn` start method; keep it (fork can deadlock).

---

## 3. Procedure for EVERY simulation run (follow in order)

1. **Archive** the current results before running anything:
   copy `results/` and `rig_setpoints/` to `results_archive/<YYYY-MM-DD_HHMM>_<reason>/`.
2. **Record the starting point**: code version (`VERSION` file), `sim.param_source()`, package versions,
   CPU count, the exact command you will run, and why the students want it.
3. **Confirm the checks pass** (`python3 run_all.py --quick`) if anything changed since the last pass:
   code, parameters, or package versions.
4. **Run the command exactly as listed in section 4.** Do not change seeds, sea-state grids, steepness limits,
   run lengths or candidate settings unless the students ask; if they do, record it as a NEW experiment with
   a new name, never as a replacement of an old one.
5. **Check the run finished properly**: exit code 0, the expected output files exist and have new
   timestamps, the number of runs equals the expected number (section 4), no NaN/inf values, no
   warnings other than Capytaine's known "irregular frequencies" notice.
6. **Sanity-check the physics** before believing anything:
   - Calm or tiny seas give near-zero power; power rises with wave height.
   - Gross active power should scale roughly as Hs^2 at fixed period (exponent 1.8-2.4).
   - Single and double with identical waves should differ by percent-level amounts, not by factors, unless
     the arms whirl (max angle > 180 deg).
   - Results from the same command on the same code and parameters must reproduce exactly.
   If something looks off, say so and investigate before analysing.
7. **Compare with the previous run** (from the archive): list every headline number that changed by more
   than 5 % and explain why (parameters? code? seeds?). Unexplained changes are a red flag; report them.
8. **Rebuild the database**: `python3 science_review.py` then `python3 export_results.py`
   (outputs `results/database/poseidon_results_database.xlsx` + CSVs). Read the review summary.
9. **Report** to the students using the session report format (section 10).

---

## 4. Run menu (exact commands, what they answer, expected size and time)

Times are for 2 CPU cores; scale roughly with 1/cores. "Records" = sea states x seeds.

| Command | Answers | Expected output | Time (2 cores) |
|---|---|---|---|
| `python3 run_plan.py --stage pilot / final / smoke` | Runs a whole documented campaign with checks, archive, database and manifest (see FINAL_RUN_PLAN.md). Preferred way to run anything big. | results/run_manifest_<stage>.json | pilot ~1 h, final ~100k runs, ~14 CPU-h |
| `python3 run_all.py --quick` | Is the code still correct? | 42 [PASS] | 2-10 min |
| `python3 ocean_campaign.py` | H1-H5 on 25 ocean sea states (35 minus 10 too steep), dev seeds 101-102, test 901-903, 300 s | results/ocean_pilot.json/.csv, ocean_raw_runs.json (50 dev + 75 test records) | ~10 min |
| `python3 ocean_campaign.py --test-seeds 10 --T 600` | FINAL locked campaign. Run ONCE, only after the rig parameters are measured and the students say "final" | same files; 250 test records | ~2 h |
| `python3 switching_campaign.py` | Does the switching interface beat both fixed interfaces? (controller 0.1/0.3/1 mW) | results/switching.json, switching_raw_runs.json, switching.png | ~8 min |
| `python3 freq_response.py` | Resonance: up/down sweeps, single vs double | results/freq_response.json | ~8 min |
| `python3 regime_map.py` | When does the second joint help? (bench, 7 levels x 6 seeds) | results/regime_map.json/.png | ~6 min |
| `python3 buoy_design.py` | Drum test buoy: mass, stability, periods, expected power | results/buoy_design.json/.png | ~15 min |
| `python3 rig_replay.py` | Motor setpoints for the rig; which sea states fit | rig_setpoints/*.csv + summary.json | ~5 min |
| `python3 ocean_figures.py` then `python3 export_vis.py` | Figures + judge visualizer from current results | results/*.png, visualizer/*.html | ~2 min |
| `python3 uncertainty.py --draws 200` | Do H1-H4 survive measurement error in the hardware numbers? (dev seeds only) | results/uncertainty.json/.png | ~3.4 CPU-h |
| `python3 science_review.py` + `python3 export_results.py` | Independent checks + the results database | results/database/* | <1 min |

Notes:
- Dev seeds choose ONE resistor and ONE damping value per configuration using mean normalised power
  ("robust_pick"); those choices are frozen, then test seeds are run. Never change this after seeing test results.
- Sea states steeper than Hs/Lp = 1/20 (ocean) or 1/15 (bay) are excluded on purpose (breaking waves,
  linear theory invalid). Keep it.
- The first ocean run without that filter is kept as `results/ocean_pilot_v0_unfiltered.json` (a documented
  methods correction). Never delete it.

---

## 5. Measured hardware parameters

- The students fill `data/rig_params.json` from `data/rig_params_TEMPLATE.json`. Each entry:
  `{"value": number, "sd": uncertainty, "unit": "...", "how": "how it was measured"}`.
  Allowed names: m1 m2 l1 l2 J1 c1 c2 tauc epsw Ke Rw Vd eta, plus raw N, Ke_motor, Jrotor (Ke and J1 are
  derived from them). Unknown names, zeros in masses/lengths, or negative values raise an error on purpose.
- `sim.default_params()` loads the file automatically; `sim.param_source()` says which values are measured.
  Code overrides (e.g. the Vd = 0.3 V sensitivity case, the drum buoy's mini pendulum) still win.
- When the file appears or changes: archive, run `run_all.py --quick`, re-run the campaigns the students
  need, and produce a table "placeholder vs measured" for every headline number.
- Uncertainty (when asked): sample parameters from value +/- sd (normal, truncated at 0), rerun the H1-H4
  comparisons on DEV seeds only (e.g. 200 draws), and report how often each conclusion flips.
  Write this as a new script with a test; do not modify the campaign files.

---

## 6. Rig and field data

- Rig trials: students record `data/rig_trials.csv` (template `data/rig_trials_TEMPLATE.csv`). Run
  `python3 validate_rig.py data/rig_trials.csv`. Report slope and intercept with 95 % CIs, Lin's CCC,
  NRMSE and Bland-Altman bias and limits, not just R^2. Compare with the success criteria the students wrote
  in their Research Plan; ask them for those criteria if you don't have them.
- Field logs: one CSV per logger power-up in `data/field/<date>/`. For each block (between button markers):
  `python3 field_analysis.py <LOG.CSV> --R <measured load ohms> --design-index 1 --config double|single
  --enc1-zero <counts> --enc1-sign 1|-1 --t0 <s> --t1 <s>`. Results go to `results/field/`.
- Exclusions: a block may be excluded only for a reason written down BEFORE looking at its energy result
  (logger dropped samples, roll/pitch > 0.5 meaning multi-directional waves, a boat wake, the buoy touched
  the dock). Keep an exclusions table with the reason for each.
- Pairing: double vs single (and active vs passive) are compared between NEIGHBOURING alternating blocks of
  the same session. Use `stats_tools.paired_compare`.
- NOAA reference: note the nearest CBIBS/NDBC buoy's Hs and period for the same hours (students download it).

---

## 7. Statistics and analysis standards

- Report only TEST-split rows for simulation results. Dev rows exist for tuning and for the overfitting check.
- Comparisons are PAIRED (same seed = same waves). Use `stats_tools.py`: Wilcoxon signed-rank (primary),
  paired t and sign test (support), Holm correction across the pre-registered hypotheses, bootstrap 95 % CIs,
  Cohen's dz, geometric-mean ratios. Do not use Welch's t-test for paired data.
- Always give an effect size with a confidence interval; never a p-value alone. With thousands of simulated
  runs almost any difference is "significant"; say whether it is large enough to matter.
- Report negative and null results as clearly as positive ones.
- Do not go fishing: if you test something that was not pre-registered, label it EXPLORATORY.
- Watch for simulation artefacts: values at grid edges, settings at the end of a candidate range (the true
  optimum may lie outside), seeds that behave very differently, near-zero denominators in percentages.

---

## 8. Figures

- Every figure: axis labels with units, a title saying SIMULATION or MEASURED, the parameter source, and
  the script that made it. Save as PNG (160 dpi) plus the data behind it as CSV.
- Log axes when values span more than 2 decades; mark values <= 0 explicitly rather than hiding them.
- Colour-blind-safe colours; the same colour for the same configuration in every figure
  (single = lavender #b48ad8, double = navy #1f3b73, passive = orange, active = green).
- Make figures that answer one question each. Do not design the poster; the students do.

---

## 9. Getting results into the Google Sheet

You cannot edit the Google Sheet directly unless a Google Drive/Sheets connector is available to you.
After `export_results.py`, tell the students one of:
- Upload `results/database/poseidon_results_database.xlsx` to Drive folder "05 Experiments & Data"
  (Drive converts it to a Sheet; delete the older copy), or
- Run the Colab notebook `Poseidon_Colab.ipynb` step 6, which updates the live Sheet
  "Poseidon Results Database" in place.
The database tabs: 00_README, data_dictionary, ocean_runs, ocean_states, hypotheses, switching_states,
switching_runs, freq_response, regime_runs, buoy_designs, buoy_design_states, rig_replay, field_sessions,
rig_trials, review_*, provenance. If you add a new result file, add it to export_results.py with
data-dictionary entries.

---

## 10. End-of-session report (always, in this format)

1. What we were trying to find out (one sentence, in the students' terms).
2. Commands run, with code version, parameter source, package versions, CPU count, run time.
3. Check status (`run_all.py --quick`): all pass / which failed.
4. Results: the 3-5 numbers that matter, each with its CI and whether it is SIMULATION or MEASURED.
5. What changed since the last run, and why.
6. Anything odd, uncertain, or that needs a decision from the students.
7. Files produced or changed (paths).
8. Suggested next step (one or two), and a question that tests whether the students understood today's result.
9. AI Use Log row for the students to paste:
   `Date | Tool (Claude Science or Claude Code) | Task | What the AI produced | What we checked/kept`
   (leave the last column for the students to fill in).

---

## 11. Teaching mode (the students will be interviewed by judges)

When the students ask "explain", "quiz us", or seem unsure: explain step by step from first principles
(Lagrangian mechanics, added mass and radiation damping, why the generator sees relative speed, why the
diode drop matters at milliwatts, why paired statistics), then ask 3-5 questions and correct their answers.
Point them to the matching test in METHODS_OCEAN.md that proves each piece of the code is right.

---

## 12. First message to send me (students: paste this to start a session)

"Read AGENT_BRIEF.md, CLAUDE.md and METHODS_OCEAN.md. Then do section 2 (setup and checks) and give me the
section 10 report. Do not run any campaign yet."
