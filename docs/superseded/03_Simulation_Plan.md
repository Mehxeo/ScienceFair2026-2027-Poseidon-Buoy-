---
title: "Simulation Plan"
---

# Simulation plan

Plan on about **30,000 runs in seven campaigns**. Each 300 s run takes under a second with the numba simulator, so the whole plan runs in a few hours on a laptop if each wave sequence is generated once and reused. Run counts come from the pilot's run-to-run spread.

## How many runs

| # | Campaign | What it answers | Runs |
|---|---|---|---|
| S0 | Verification (`tests.py`) | Is the physics and numerics still right? | 9 checks after every code change |
| S1 | Rig replica | Does the model match the real fixed-load sweep? | 8 loads × 15 regular waves × 3 repeats = 360 |
| S2 | Passive map | Best fixed load in every wave condition | 9 loads × 105 conditions × 3 seeds = 2,835 |
| S3 | Main benchmark | Does each controller beat the best fixed load? | ~10 controllers × (100 dev + 400 locked test) = 5,000 |
| S4 | Break-even map | Where does the active converter start paying off? | 5 diode drops × 400 sequences = 2,000; efficiency and controller power in post-processing |
| S5 | Uncertainty | How sure is the break-even line, given measurement error? | 200 parameter draws × 50 sequences × 2 = 20,000 |
| S6 | Real-ocean check | Does the result hold on real buoy wave records? | 30 records × ~10 controllers = 300 |

**Why 400 test sequences:** in the pilot, the active converter's run-to-run spread was about 32% of the mean. 60 sequences gave a 95% CI of ±8%; 400 shrink it to about ±3%, which is what you need near the break-even line.

**Why efficiency and controller power need no extra runs:** in the model they don't change the pendulum's motion, only how much energy you keep. Simulate once, then apply every value afterward. Only the diode drop changes the motion.

## Which waves

All frequencies are at rig scale (the real ocean is about 6.3 times slower).

| Family | Parameters | Purpose | Used in |
|---|---|---|---|
| 1. Regular (single sine) | 0.3–1.5 Hz in 5 steps × 3 amplitudes (0.5, 1, 2 cm) | Frequency response; easiest match against the rig | S1 |
| 2. Steady irregular (JONSWAP) | Peak 0.45–1.05 Hz (7) × RMS 0.5–2 cm (5) × γ = 1, 3.3, 7 | Passive map | S2 |
| 3. Changing conditions | 3 sea states per 300 s run, 10 s transitions | Main benchmark | S3–S5 |
| 4. Mixed sea (two peaks) | Wind sea + swell, e.g. 0.5 and 0.95 Hz, split 30/70 to 70/30 | Trips up single-peak assumptions | S3 (25%) |
| 5. Wave groups and calms | 5–10 big waves, then 20–40 s below cut-in | Where the active converter gains most | S3 (15%) |
| 6. Real buoy records | 30 scaled NOAA NDBC spectra across seasons | Not an artifact of synthetic spectra | S6 |

**Rig limits:** discard and redraw any sequence beyond ±8 cm base displacement or 3 m/s² base acceleration, and record how many were dropped.

**S3 mix (400 locked test):** 240 changing-conditions, 100 mixed-sea, 60 wave-groups. Dev set (100) drawn the same way from different seeds.

## Real ocean data

NOAA's National Data Buoy Center publishes spectral wave density (`swden`) for current and previous years, also as NetCDF via OPeNDAP ([archive](https://www.ndbc.noaa.gov/data/historical/), [data index](https://ndbc.noaa.gov/faq/dataindex.shtml)).

**Froude scaling, λ = 40:** f_rig = f_ocean × √40 (≈ 6.3), x_rig = x_ocean / 40.

| Real sea | Peak period | Hs | Rig peak | Rig RMS motion |
|---|---|---|---|---|
| Calm swell | 12 s | 1 m | 0.53 Hz | 0.6 cm |
| Typical coastal | 8 s | 2 m | 0.79 Hz | 1.25 cm |
| Rough | 7 s | 3 m | 0.90 Hz | 1.9 cm |

Pick two buoys on different coasts, five records per season per buoy. Say "base motion with ocean-derived spectra", not "ocean waves": the rig moves sideways; a buoy heaves and pitches.

## Order of work and gates

1. Measure rig parameters (tutorial Step 7) → `default_params()`.
2. S0 passes.
3. Real fixed-load sweep + S1 on the same 15 waves. **Gate 1:** within 20% at most loads, same best load. If not, fix the model first.
4. S2 passive map (best fixed load + low-drop baseline).
5. Generate and freeze 100 dev + 400 test sequences with seeds and a hash.
6. Tune controllers on dev only; freeze settings to a config file.
7. S3 on the locked test set, once.
8. S4 + S5. **Gate 2:** pick 3–4 settings predicted to clearly win, clearly lose, and sit near the line.
9. Test those settings on the rig, 12+ paired sequences each. **Gate 3:** each lands on the predicted side. This is the headline.
10. S6 as the final robustness check.

## Rules that keep it fair

- Lock the test set; never look at test results while tuning.
- Pair everything; report per-sequence differences vs the best fixed load with 95% bootstrap CIs.
- Always subtract controller and sensor power.
- Compare against the best passive circuit, including a low-drop rectifier.
- Report every run, including negative results and dropped sequences.
- Use git; every result file records commit, parameters and seeds.
- Disclose AI use on Form 2A; keep the AI log.
