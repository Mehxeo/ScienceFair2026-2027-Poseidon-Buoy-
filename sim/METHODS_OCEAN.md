# Ocean mode: methods, assumptions, verification

AI-generated code (Claude, Nov 2026). Disclose on Form 2A and in the AI Use Log.
The students must be able to explain every assumption below. Judges will ask about them.

## What the model does
1. **Waves.** Irregular seas from a JONSWAP spectrum (γ = 3.3, DNV form), or a measured NOAA NDBC
   `swden` spectrum (`sea.load_ndbc_swden`). Each record is 150 random-phase components with jittered
   frequencies (0.25–4.0 rad/s), so it does not repeat. Linear (Airy) deep-water waves.
2. **Buoy.** Floating vertical cylinder (radius 0.5 m, draft 0.5 m, freeboard 0.3 m, centre of gravity
   0.30 m below the waterline). Added mass, radiation damping and wave excitation forces come from
   **Capytaine 3.0** (boundary element method, open-source; Ancellin & Dias 2019). Hydrostatics are
   analytic. Extra viscous damping of 5 % of critical in heave and pitch represents drag that linear BEM
   ignores. The buoy response is the linear frequency-domain solution (RAO) in surge, heave and pitch.
3. **Hinge motion.** The pendulum hinge is on the buoy axis 0.15 m above the waterline. Its acceleration
   is computed exactly from the buoy motion, including the pitch terms (h φ̈ cos φ − h φ̇² sin φ …).
4. **Pendulum + generator.** The same double-pendulum and generator model as bench mode (`sim.py`),
   driven by the hinge acceleration, with gravity replaced by g + a_z. The generator sees the
   **relative** speed between the upper arm and the buoy hull (that is what spins the belt).
5. **Configurations.** Double pendulum (elbow free) vs single pendulum = the same hardware with the
   elbow pinned (rigid link, masses at l1 and l1 + l2). Only the extra degree of freedom differs.
6. **Interfaces compared.** Passive: diode bridge (0.5 V or 0.3 V drop) + resistor. Active: converter
   that commands torque −c·ω (current-limited), delivering η·P to the bus; the controller's own power
   (P_aux) is subtracted. Converter efficiency η and P_aux are **assumed** until measured on the rig.

## Fairness rules (bias controls)
- Every sea state uses identical waves for passive and active (paired comparison, same random seed).
- One resistor and one damping setting are chosen for the whole sea-state grid using **development seeds
  only** (101, 102). Results are reported on separate **test seeds** (901–903) never used for tuning.
- Selection rule: maximise mean *normalised* power across sea states, so one energetic sea cannot
  dominate the choice. Both interfaces get the same tuning effort (7 resistor values vs 5 damping values).
- Sea states steeper than Hs/Lp = 1/20 are excluded: such seas break and violate linear wave theory.
  An earlier run without this filter is kept (`results/ocean_pilot_v0_unfiltered.json`) and should be
  reported as a methods correction, not hidden.
- Statistics are paired (same waves through both arms): Wilcoxon signed-rank (primary), paired t and
  sign test, Holm correction across the 5 hypotheses, bootstrap 95 % CIs, effect sizes (`stats_tools.py`).
- Results that look extreme (percent gains in the thousands) occur where passive power is ~0 because the
  pendulum cannot overcome the diode drop. Report absolute mW alongside percentages.

## Verification (tests_ocean.py, all pass)
| Test | What it checks | Result |
|---|---|---|
| O1 | Analytic hydrostatics vs Capytaine mesh | heave 0.6 %, pitch 1.6 % |
| O2 | Long-wave limit: buoy follows the water | heave 0.994, surge 0.995, pitch/k 0.987 (→1) |
| O3 | BEM mesh convergence | 0.49 % change on refinement |
| O4 | Ocean code with a level buoy equals bench code | exact match |
| O5 | Calm water gives zero energy | 0 |
| O6 | Generated sea has the requested Hs (m0 = Hs²/16) | 1.002 |
| O7 | Time-step convergence | 0.0 % |
| O8 | Pendulum force small vs buoy weight (justifies one-way coupling) | 0.7 % |
| O9 | Energy audit: change in mechanical energy = work by the moving buoy (frictionless), double and single | error 3×10⁻⁸ |
| O10 | Single (pinned-elbow) small-swing period = compound-pendulum formula | 1.2178 s vs 1.2178 s |
| O11 | Double pendulum normal-mode periods = linear eigenvalue theory | 1.2305 / 0.5737 s, exact |
| O12 | Calm sea counted as 100 % inactive by both inactive-time definitions | pass |
| F1 | `field_analysis.py --selftest`: synthetic logger file from the simulator (random heading, sensor noise, micros() wrap) | heading exact, Hs within 3 %, pitch 0.4 %, energy 0.2 %, arm-angle RMS 0.2 % |
| F2 | BEM lid (irregular-frequency removal) leaves results unchanged below 4 rad/s | 0.02 % |
| S1–S3 | Switching interface reproduces always-passive / always-active exactly when forced; calm sea stays asleep | exact |
| V1 | `validate_rig.py --selftest`: agreement statistics catch a model that is 20 % high | slope 0.79, CCC 0.88 while R² = 0.995 |

Buoy natural periods: heave 1.75 s, pitch 1.88 s. Pendulum natural frequency ~0.8 Hz (1.2 s).

## Limitations (say these before a judge does)
- Linear theory: large buoy motions, breaking waves, green water and mooring are not modelled.
- 2-D: waves from one direction; no roll or yaw. Real seas are directional (spreading).
- One-way coupling: the pendulum does not change the buoy motion (justified by O8 for this size).
- Converter η and P_aux are assumptions; the break-even budget column says how much controller power
  the active interface can afford, which is the quantity the bench rig must measure.
- A 1 m buoy responds most to short waves (2–5 s). Typical ocean swell (8–12 s) moves it gently, so
  harvest there is small. This is a real physical result, not a code error.
- Capytaine flags irregular frequencies above ~6.8 rad/s; the wave band used stays below 4 rad/s.

## Reproduce
    pip install -r requirements.txt
    python3 run_all.py --quick     # all verification (~5 min)
    python3 run_all.py             # everything (~1 h on 2 cores; Colab high-RAM CPU is fine)
    python3 ocean_campaign.py --test-seeds 10 --T 600   # bigger final campaign for the paper
Other tools: `freq_response.py` (up/down sweeps), `regime_map.py` (when does the second joint help),
`rig_replay.py` (motor setpoints from simulated buoy motion, with rig-limit and energy-error checks),
`validate_rig.py data/rig_trials.csv` (sim vs rig agreement), `site_annual.py <NOAA stdmet file>`
(annual energy at a real site). Real-water test: `buoy_design.py` (buildable 55-gal drum buoy), `firmware/poseidon_logger` (ESP32 logger), `field_analysis.py` (logger file -> sea state, hull and pendulum checks), `FIELD_TEST_GUIDE.md`. Switching interface: `switching.py`, `switching_campaign.py`, `SWITCHING_RESULTS.md`. Findings and the audit of 2026 claims: `FINDINGS_AND_2026_CLAIMS_AUDIT.md`.
