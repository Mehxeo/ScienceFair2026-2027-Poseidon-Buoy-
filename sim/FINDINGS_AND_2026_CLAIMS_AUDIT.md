# Findings and audit of the 2026 claims (read before planning the 2027 poster)

AI-generated analysis (Claude, Nov 2026). Disclose on Form 2A. The conclusions and the poster
are yours to write; this file tells you what the simulations show and what a judge will test.

## 1. Where last year's pieces now live in the code
| 2026 poster element | 2027 code | What changed |
|---|---|---|
| Single vs double pendulum | `ocean_sim.py` `single=1` | Single = same hardware with the elbow **pinned** (same masses, length, generator), so only the extra joint differs |
| Sinusoidal / multi-frequency / stochastic waves | `sea.py` (JONSWAP, two-peak, real NOAA spectra), `freq_response.py`, `regime_map.py` | Waves now move a floating buoy (BEM hydrodynamics), not the pendulum directly |
| Energy (J) and power | all campaigns | unchanged definition, P = V²/R integrated |
| Inactive time (V < 0.05 V) | `inactive_V` + new `no_output` | 0.05 V EMF mostly measures whether the arm moves; with a diode bridge nothing reaches the load below ~0.5 V, so `no_output` is the honest "dead time" |
| Welch's t-test | `stats_tools.py` | paired tests (Wilcoxon, paired t, sign test), Holm correction, bootstrap CIs, effect sizes |
| Sim vs physical R² = 0.994 | `validate_rig.py` | slope/intercept CIs, Lin's CCC, NRMSE, Bland–Altman; predictions made from the rig's *measured* motion |
| Euler–Lagrange model, RK4 | `sim.py`, `ocean_sim.py` | now independently audited: energy balance (error 3×10⁻⁸), normal-mode periods vs theory (exact), compound-pendulum period (exact) |
| Scale-up to global energy | `site_annual.py` | occurrence-weighted annual energy at a real NOAA buoy site |

## 2. What the simulations show (pilot, 25 sea states × 3 locked test seeds)
- **Active vs passive (the 2027 question).** With a 0.3 mW controller at 85 % efficiency, active
  conversion beats the passive diode bridge in 20 of 25 sea states, for both pendulums
  (median +0.99 mW, 95 % CI +0.26 to +2.50; Wilcoxon p ≈ 1e-4 after Holm correction).
  It fails in long, gentle swell, where the controller costs more than it gains. The break-even
  controller budget runs from ~7 mW (short, steep seas) to 0.03 mW (small 12 s swell).
- **Single vs double inside the buoy.** The pinned-elbow single pendulum harvested slightly
  **more**: double/single ≈ 0.92 (active, 95 % CI 0.85–0.96; double lost in 25/25 states) and
  double had ~1 percentage point **more** inactive time.
- **Regime map (bench, broadband shaking 0.3–1.5 Hz).** Double/single = 0.80–0.87 at gentle to
  strong shaking (0.2–1.6 m/s² RMS). It crosses above 1 (≈1.2×) only at violent shaking
  (6.4 m/s² RMS), where the arms whirl through full rotations. **The second joint pays off only in
  the chaotic, large-swing regime**, which a 1 m buoy in real seas does not reach.
- **Resonance.** Harmonic sweeps (up and down) show both pendulums peaking at 0.80 Hz, half-power
  widths 0.066 Hz (double) vs 0.082 Hz (single). In this model the double pendulum is not
  broadband at bench amplitudes.
- **Buoy physics.** A 1 m buoy resonates near 1.8–1.9 s. Typical ocean swell (8–12 s) barely moves
  it, so harvest there is tiny. Passive harvest needs short, steep seas.
- **Rig replay.** Even calm full-scale buoy motion needs about ±0.3–0.4 m of stroke and ±15–35° of
  tilt (`rig_setpoints/summary.json`). A tabletop rig cannot replay real buoy motion; it should
  validate the model on motions it *can* produce, and the validated model carries the ocean result.

These are model results with placeholder hardware numbers. Measure your real masses, lengths,
friction, generator constant and controller power, put them in `default_params()`, and re-run
`run_all.py`. The conclusions can change; that is the point of measuring.

## 3. 2026 claims a 2027 judge will probe
Last year's project won a Third Award, and these are the places a judge at the top level will
push. Each one is also a chance to show growth.

1. **"3.47× higher energy" / "94 % less inactive time."** With identical hardware and only the
   joint changed, this model does not reproduce it except in the violent, whirling regime.
   Check last year's code: was the single pendulum the same mass and length? Was the forcing
   large enough to make the double pendulum whirl? If the control differed, the 3.47× compared two
   different machines, not one vs two joints.
2. **"Eliminates resonance limitations" / broadband plateau.** Not reproduced by up/down sweeps.
   A plateau needs evidence from a measured frequency sweep.
3. **Welch's t-test, p < 0.001.** Both arms saw the same waves, so the test must be paired. With
   10,000 simulated trials, almost any difference gives p < 0.001. Effect sizes and confidence
   intervals carry the meaning.
4. **R² = 0.994 for sim vs experiment.** R² measures correlation, not agreement: a model that is
   always 20 % high still scores R² ≈ 0.995 (`validate_rig.py --selftest` demonstrates this). The
   2026 plot also had a visible offset from the 1:1 line. Report slope, intercept, CCC and
   Bland–Altman instead.
5. **Scale-up claims (830× density, 2 m buoy ≈ 30 m wind turbine, ~8000 TWh/yr, 13 % → 22 %).**
   These do not follow from the physics. Wave power is set by wave height, period and capture
   width, not by a water/air density ratio, and an internal pendulum captures only a small
   fraction of what the hull feels (milliwatts here for a 1 m buoy). Drop these claims. Use
   `site_annual.py` with real NOAA data for a number you can defend.

## 4. Possible directions (your decision)
- Active-conversion break-even map, validated on the rig (what you have planned).
- "When does a second joint help?" The regime map shows a crossover; measuring it on the rig
  would test a clear, falsifiable prediction.
Pick one primary question and register it in the research plan before collecting the final data.

## 5. On "grand award worthy"
No code can guarantee an award. At this level judges reward a sharp question, methods that rule
out bias, real measured data that test the prediction, honest limits, and students who can
explain every equation and choice without notes. The code supplies the methods. The rig data and
your understanding decide the rest.
