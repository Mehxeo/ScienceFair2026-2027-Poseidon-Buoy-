---
title: "Claude Code Prompt Library (updated Nov 28)"
---

# Claude Code prompt library

Copy these one at a time into Claude Code, in order. Each prompt is one session. After each, check the result yourselves (the "Check" line), commit to git, and add a row to the AI Use Log.

**Setup once:** create a git repo, unzip `poseidon_sim_v5.zip` into it, copy `CLAUDE.md` (in this folder) to the repo's top level, then run `pip install -r requirements.txt` and `python3 run_all.py --quick` (every line must say PASS).

**Nov 28 update:** Phases A–J below were written for the bench-only pilot. They still apply to the rig. Phases K–O (end of this document) cover the ocean model, single vs double, field test and switching interface; where they overlap, K–O win.

**Never ask Claude Code to write** your research plan, abstract, poster, paper or citations. That's an ISEF rule.

## Phase A — Understand the code (December, week 1)

**A1. Tour of the repo**

```
Read CLAUDE.md and every .py file. Give us a plain-English tour: what each file does,
how data flows from wave generation to energy totals, and which numbers are placeholders.
Don't change any code.
```

Check: you can draw the data flow on paper without looking.

**A2. Equations of motion, line by line**

```
Walk us through deriv() in sim.py line by line. Derive the double-pendulum equations with a
moving base from the Lagrangian, step by step, and show where each term appears in the code.
Then give us 3 practice questions to test our understanding.
```

Check: one of you re-derives the mass matrix by hand on paper.

**A3. Run and explain the tests**

```
Run tests.py. For each of the 9 tests, explain what physical law or numerical property it checks
and what a failure would mean. Suggest any test that is missing.
```

## Phase B — Put in the real rig's numbers (December, week 2)

**B1. Parameter file**

```
Create data/rig_params.json holding every parameter in default_params() with fields: value, unit,
uncertainty, how_measured, date. Change default_params() to load it, keeping the old values as a
fallback with a printed warning. Add a test that the file loads and has every key.
```

**B2. Calibration helpers**

```
Write calibration.py with functions that take our CSV logs and return: Ke from a voltage-vs-speed
sweep (linear fit with uncertainty), winding resistance average, diode drop vs current, and
friction (fit both viscous and Coulomb decay to a free-swing angle log, report which fits better).
Include a fake-data test for each function. Plot each fit to figures/calibration/.
```

Check: run each function on the fake data and confirm it recovers the known answer.

## Phase C — Wave generator (December, week 3)

**C1. All six wave families**

```
Write waves.py that generates the six wave families in the Simulation Plan: regular, steady
JONSWAP, changing conditions, two-peak mixed seas, wave groups with calms, and scaled NDBC
spectra (Froude lambda = 40). Every function takes a seed and returns base acceleration at
dt/2 plus displacement. Add a rig-limit filter (+/-8 cm, 3 m/s^2) that redraws and counts rejects.
Save sequences to data/sequences/<family>/<seed>.npz with a manifest CSV and SHA-256 hashes.
Test that the same seed always gives identical arrays and that spectra peak where expected.
```

**C2. NDBC downloader**

```
Write ndbc.py that downloads historical spectral wave density (swden) files for two stations we
choose, picks 5 records per season per station, and saves the spectra with station, date and
hour. Then convert each to a rig-scale time series with waves.py. If the network is blocked,
tell us exactly which files to download by hand and where to put them.
```

## Phase D — Rig replica and validation (January, week 1)

**D1. S1 campaign**

```
Write campaigns/s1_rig_replica.py: 8 load resistances x 15 regular waves (5 freqs 0.3-1.5 Hz x 3
amplitudes) x 3 repeats, using rig_params.json. Output a tidy CSV (one row per run) with energy,
mean power, peak angle, and the inputs. Then write compare_rig.py that reads our measured CSV from
the real sweep in the same format and plots simulated vs measured energy with a y=x line and
percent error per point.
```

Check: Gate 1 — within 20% at most points, and the best load matches.

**D2. If it doesn't match**

```
Simulated and measured energy disagree (plots attached in figures/). List the most likely causes
in order (friction model, Ke, belt losses, inertia, diode model), how each would show up in the
plots, and a test we can run on the rig to check each one. Don't change the model until we agree.
```

## Phase E — Passive map and sequences (January, week 2)

**E1. S2 passive map**

```
Write campaigns/s2_passive_map.py: 9 loads x 7 peak freqs x 5 RMS levels x gamma {1, 3.3, 7} x 3
seeds, using cached sequences. Use multiprocessing and a progress bar. Output a CSV and a heatmap
of best load per sea state, plus how much each sea state loses with the single best fixed load.
Also compute the best fixed load for a low-drop rectifier (Vd = 0.3 V) as a second baseline.
```

**E2. Freeze dev and test sets**

```
Generate 100 dev and 400 test sequences with the S3 mix (60% changing, 25% two-peak, 15% groups),
different seed ranges for each. Save them, write the manifest with hashes, and make the test
folder read-only. Write a check script that fails loudly if any test file's hash changes.
```

## Phase F — Controllers and the main benchmark (January, weeks 3–4)

**F1. Controller module**

```
Refactor the controllers into controllers.py with one class per controller: fixed load, MPPT,
threshold, COAST-lite, within-swing switching, active converter (fixed damping), active converter
with scheduling. Each has a clear parameter set and an energy cost per decision. Keep simulate()
fast (numba). Add a test that each controller gives the pilot's numbers on 5 pilot sequences.
```

**F2. Tune on dev only**

```
Write tune.py that tunes each controller's parameters on the DEV set only (grid search, clearly
listed grids), then writes the frozen settings to configs/frozen_<date>.json. Print the dev scores.
Do not load or touch the test set.
```

Check: open the JSON and agree on every setting before going on.

**F3. S3 on the locked test set**

```
Run campaigns/s3_benchmark.py once on the 400 test sequences with configs/frozen_<date>.json.
Report each controller's net energy change vs the best fixed load: mean, median, 95% bootstrap CI,
fraction of sequences improved, worst case. Break results down by wave family. Save everything
to results/s3_<date>/ with the git commit hash.
```

## Phase G — Break-even map and uncertainty (February, week 1)

**G1. S4 break-even map**

```
Write campaigns/s4_breakeven.py: simulate the active converter and the best passive load for diode
drops {0.2..0.6 V} on the test set, then in post-processing sweep converter efficiency 0.5-0.95 and
controller power 0.05-2 mW. Draw the break-even contour (net gain = 0) on an efficiency vs
controller-power plot, one line per diode drop, with our measured rig values marked.
```

**G2. S5 uncertainty**

```
Write campaigns/s5_uncertainty.py: draw 200 parameter sets from rig_params.json means and
uncertainties, run 50 test sequences each, and show the break-even line as a band (5th-95th
percentile). Tell us which parameter moves the line the most (a tornado chart).
```

**G3. Pick hardware test points**

```
From the S4/S5 results, propose 3-4 settings (converter efficiency, controller power, rectifier)
that we can actually build on the rig: one clearly winning, one clearly losing, one or two near
the line. For each, give the predicted net gain with its uncertainty band.
```

## Phase H — Firmware for the rig (January, alongside D–F)

**H1. Logger Pico (MicroPython)**

```
Write MicroPython for a Raspberry Pi Pico 2 that logs at 1 kHz: AS5600 #1 on I2C0 (GP4/GP5),
AS5600 #2 on I2C1 (GP6/GP7), LIS3DH on I2C0, INA228 at 0x40 and 0x41 on I2C0 (voltage, current,
energy registers). Timestamp each sample, start on a rising edge on GP15 (sync), stream binary to
USB, and include a Python receiver for the laptop that saves CSV. Explain the timing budget.
```

**H2. Wave-maker Pico**

```
Write MicroPython for a second Pico 2 that plays a position trajectory (100 Hz, from a file we
upload) on a DM542 stepper driver via STEP/DIR on GP2/GP3, with acceleration limits, a homing
routine, a soft travel limit of +/-150 mm, and a sync pulse on GP15 at start. Include a laptop
script that converts our sequence .npz files to the trajectory format.
```

**H3. Nucleo controller (C/Arduino)**

```
Write firmware for the STM32 NUCLEO-L031K6 that (a) switches the 8-resistor load bank through
MOSFET gates on D2-D9, and (b) runs a current loop on the DRV8874 (IN1/IN2 PWM, IPROPI on an ADC)
to emulate damping torque = c x speed, with speed from back-EMF. Use low-power sleep between
control ticks. Add a mode that just sleeps, so we can measure baseline power with the PPK2.
```

Check: measure each mode's power with the PPK2 and put it in rig_params.json.

## Phase I — Hardware trials and analysis (February, weeks 2–3)

**I1. Trial analysis pipeline**

```
Write analyze_trials.py that reads our logger CSVs, integrates INA228 #1 and #2 energy, computes
net energy per run, pairs runs by sequence ID, and reports each setting vs the best passive
baseline with bootstrap CIs. Overlay the results on the S4 break-even map from simulation.
Flag any run with sync problems or missing samples instead of silently dropping it.
```

**I2. S6 real-ocean check**

```
Run all frozen controllers on the 30 scaled NDBC records and report results per station and season.
```

## Phase J — Figures and checking (February, week 4)

**J1. Figure set**

```
Make publication-quality figures (PNG + SVG, readable at poster size): rig validation (sim vs
measured), passive map heatmap, S3 controller comparison with CIs, break-even map with hardware
points, uncertainty band, and an example time series. Use one consistent color scheme. Do not add
titles or captions with conclusions; we will write those ourselves.
```

**J2. Red-team our results**

```
Act as a skeptical ISEF judge with an engineering PhD. Read results/ and our figures and list the
10 hardest questions you would ask, and every place our analysis could be wrong or unfair.
Don't soften it.
```

**J3. Reproducibility check**

```
From a clean clone of the repo, reproduce every figure with one command (make all or run_all.py).
Report anything that doesn't reproduce exactly.
```


## Phase K — Understand the ocean model (December)

**K1. Ocean model tour**

```
Read CLAUDE.md, METHODS_OCEAN.md, hydro.py, sea.py and ocean_sim.py. Explain in plain English:
added mass, radiation damping, wave excitation, RAO, and how the buoy's surge/heave/pitch become
the hinge acceleration that drives the pendulum. Then quiz us with 5 questions. Don't change code.
```

Check: each of you can explain why a 1 m buoy barely moves in 10 s swell.

**K2. Derive the pendulum-in-a-moving-buoy equations**

```
Derive the double-pendulum equations with a hinge that accelerates in x and z, from the
Lagrangian, and show where g+a_z and a_x appear in ocean_sim._deriv. Then show why the energy
audit test O9 proves the code matches the Lagrangian. Give us 3 practice questions.
```

## Phase L — Measured parameters everywhere (January)

**L1. Parameter file**

```
Create data/rig_params.json from our measured values (we will paste them), with uncertainties.
Make default_params() and buoy_design.drum_design() read it. Re-run run_all.py --quick and
show which results changed and by how much compared with the placeholder runs.
```

**L2. Uncertainty propagation**

```
Write uncertainty.py: 200 parameter draws from the measured means and errors in rig_params.json,
rerun the double-vs-single and active-vs-passive comparisons on DEV seeds only, and report how
often each conclusion flips. Use spawn multiprocessing.
```

## Phase M — Field test (January–February)

**M1. Logger bring-up**

```
Help us compile firmware/poseidon_logger for our board. Fix library-version errors only; explain
each change. Then write a 5-minute bench test that proves timestamps, IMU axes and INA219 work.
```

**M2. Analyse one field session**

```
Run field_analysis.py on every block in data/field/<date>/ using our measured load resistance and
encoder zero. Make a table: block, config, Hs, Tp, pitch measured vs predicted, energy measured vs
predicted. Flag any block where roll/pitch > 0.5 or the logger dropped samples.
```

**M3. Paired field statistics**

```
Pair neighbouring ABAB blocks and run stats_tools.paired_compare for double vs single and for
active/switching vs passive. Report effect sizes with CIs, not just p-values.
```

## Phase N — Switching interface on hardware (February)

**N1. Port the switching rule to the controller**

```
Port switching.py's decision rule (EMA of EMF^2, hysteresis, minimum dwell) to our controller
firmware. Measure its sleep and active power with the PPK2 and update the campaign assumptions.
```

## Phase O — Final checks (late February)

**O1. Red team v2**

```
Act as a hostile ISEF Grand Award judge. Using FINDINGS_AND_2026_CLAIMS_AUDIT.md and our results,
list the 10 hardest questions and the weakest point in our evidence. Do not suggest wording for
our poster or paper.
```

**O2. Reproducibility from scratch**

```
On a fresh Colab runtime, clone our repo, install requirements.txt, and run run_all.py. Confirm
every number in our results tables is reproduced exactly; list any that are not.
```
