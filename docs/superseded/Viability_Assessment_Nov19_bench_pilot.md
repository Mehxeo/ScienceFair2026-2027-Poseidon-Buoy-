# POSEIDON CONTROL — Viability Assessment, Pilot Simulation & Hardware Plan

> **SUPERSEDED.** This is the Nov 19–22, 2026 bench-only pilot. It was replaced by the ocean model and its findings; see `docs/FINDINGS_AND_2026_CLAIMS_AUDIT.md` and `sim/METHODS_OCEAN.md`. Kept unchanged as a record (copied from the Google Doc of the same name).

Nov 19, 2026 · Utsav Das

## Bottom line

**Viable, but not as written.** In a verified pilot simulation of a rig like yours, every way of switching between resistors loses to a well-chosen fixed resistor. That includes MPPT, a threshold rule, the COAST-style controller, and even an oracle that knows the true wave conditions. What does win is replacing the diode bridge + resistor with an actively controlled converter: **+71% net energy** at 85% converter efficiency, falling to **–4% to –30%** if the electronics are inefficient or power-hungry. The real research question is *when does active power electronics pay for itself at milliwatt scale*, which happens to be your own working title.

**Grand award odds.** No one can promise a Grand Award. On the ISEF engineering rubric, this project's strengths and weaknesses look like this:

- **Strong:** a real continuation with a new variable, a hardware rig you already own, a falsifiable question, and a pilot that already produced a surprising result (control strategy barely matters; the electrical interface dominates). Judges reward exactly that kind of "we tested the obvious idea, it failed, here's why" story in the interview (25 of 100 points).
- **Weak:** novelty is narrow after Fronc et al. 2026, power levels are a few milliwatts, and "ocean energy" is not yet demonstrated. A simulation-only result will not place well.
- **What moves it into contention:** (1) a bench-measured break-even map of converter efficiency × controller power × diode drop that matches the simulator, and (2) a self-powered sensor demo that runs measurably longer.

**Do this first:** measure your generator's Ke, winding resistance and diode drop. Those three numbers decide which side of the break-even line you are on.

## ISEF AI rules: what changed and what didn't

The 2026–27 ISEF rules still ban AI from writing four things: the research plan, the abstract, the poster, and your citations. A school rule can be stricter than ISEF but can't loosen it, and a project that breaks the ISEF rules can fail to qualify at the fair. ([Rules for All Projects](https://www.societyforscience.org/isef/international-rules/rules-for-all-projects/); [Society for Science AI use table](https://sspcdn.blob.core.windows.net/files/Documents/SEP/ISEF/2026/Rules/Generative-AI-Use-Table.pdf))

| Task | Allowed? | Condition |
|---|---|---|
| AI helps research, find papers, summarize | Yes | Cite it, keep a prompt log in the notebook |
| AI writes simulation code / helps pick hardware | Yes, as a cited resource | You must understand and be able to defend every line; disclose on Form 2A |
| AI reviews a draft you wrote first | Yes | Explicit citation + log |
| AI writes the first draft of plan, abstract, poster, or paper | No | Never acceptable |
| AI generates citations | No | It invents references |

The judges' interview is 25 of the 100 engineering points and scores your own understanding and independence. ([ISEF judging criteria](https://www.societyforscience.org/isef/grand-award/criteria/)) Treat the simulator below as a starting point you take apart, re-derive, and rewrite, not something to present as your own.

## Novelty: there is a real gap, but it is narrow

The closest paper, [Fronc et al. 2026](https://www.mdpi.com/2076-3417/16/4/2156), covers the obvious version of this project, and leaves four gaps you can claim.

| Question | Fronc et al. 2026 | Gap for Poseidon |
|---|---|---|
| Hardware tested? | No, Simulink simulation only; hardware listed as future work | A bench-validated result |
| Baseline | MPPT vs a fixed duty of 0.9, not an optimized fixed load | Compare against the best fixed load |
| Controller power counted? | Not reported; switching losses not modeled | Full net-energy ledger |
| Excitation | Harmonic, 8–13 Hz | Irregular, wave-like, under 1.1 Hz |
| Generators | Two BLDC motors, one at each joint, two buck–boost converters | One generator, the prototype you already have |

Other prior work makes the bar higher, not lower. [Simeone et al.](https://eprints.soton.ac.uk/427743/) built a pendulum harvester with a level-dependent load. [Lucente et al. 2025](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11941473/) derived optimal time-varying resistance for stochastic harvesters. [Cai et al. 2025](https://ideas.repec.org/a/eee/energy/v329y2025ics0360544225023801.html) showed that load resistance changes double-pendulum dynamics in experiments. "Adaptive load on a double pendulum" is not new by itself. The new part has to be the net-energy accounting, the fair baseline, and the hardware test.

## Pilot simulation: what it found

Control strategy barely matters; the electrical interface dominates. Only the active converter clears zero, and the best resistor-only idea adds 1.2%.

Pilot simulation, 60 locked test sequences × 300 s, paired against the best fixed load; controller power counted (0.25–0.3 mW MCU, 10 µW comparator).

**The model.** It's a point-mass double pendulum on a horizontally driven base (l1 = 0.25 m, l2 = 0.20 m, m1 = 0.35 kg, m2 = 0.25 kg). A brushed DC generator sits at the upper hinge through a 1:20 step-up (Ke = 0.76 V·s/rad at the hinge, Rw = 4 Ω). Electrically there's a 0.5 V Schottky bridge and a switchable load; mechanically, viscous plus Coulomb friction. Natural modes are 0.81 and 1.74 Hz. **Every number is a placeholder** until you measure your rig.

**The waves.** JONSWAP-shaped base motion, scaled to the rig: peak 0.45–1.05 Hz, 0.5–2 cm RMS, three regimes per 300 s run with transitions. Dev set (30 sequences) for tuning, locked test set (60 new sequences) for results, paired by seed.

**Verification (all passed).**

| Test | Result |
|---|---|
| Zero input → zero energy | 0 J |
| Energy conservation, 60 s chaotic free swing | drift 1.2 × 10⁻⁸ of mgl |
| Passivity: harvested < initial energy | 0.27 J < 0.74 J |
| Generator power balance | exact to 10⁻⁹ W |
| Small-angle mode vs linear theory | 0.815 vs 0.813 Hz |
| RK4 dt 2 ms vs 0.5 ms (mean energy) | 3 × 10⁻⁸ relative |
| RK4 vs DOP853 (rtol 10⁻⁹) | 4 × 10⁻⁷ relative |

**Why resistor switching fails.** The best fixed resistor (16 Ω) is within 0–11% of the best resistor for *every* stationary wave regime, and most regimes are within 3%. MPPT and the threshold rule chase noise in an irregular signal and leave the good setting. Even perfect wave knowledge buys –0.2% before controller power, so no causal controller can do better.

**Why the active converter wins.** At these speeds the generator's EMF often sits below the 0.5 V diode drop, so the passive circuit harvests nothing on small swings. A converter that commands current in proportion to speed has no dead zone. The optimizer never chose a stiffness term (k = 0 in all 35 regimes), so the gain is from removing the dead zone, not from tuning resonance.

**Robustness of the resistor result.** With frozen controllers run on mismatched physics (2× friction, –20% Ke, diode drop 0.3 or 0.8 V, 80% converter), every resistor-switching controller still lost (–5% to –45%).

## Recommended direction: map where active electronics pay off

The pivot is to make the break-even map the main result. Measure where an active converter beats the best fixed resistor, as a function of converter efficiency, controller power and diode drop. The pilot says that line runs right through the range of real hobby-grade electronics, so the answer is genuinely unknown and testable.

**Break-even lookup** (active converter with fixed damping vs best passive, 30 test sequences, % change in net energy, 95% CI in brackets):

| Passive diode drop | Converter efficiency | Controller 0.3 mW | Controller 1.0 mW |
|---|---|---|---|
| 0.5 V (standard Schottky bridge) | 85% | +82% [+69, +96] | +63% [+50, +77] |
| 0.5 V | 70% | +49% [+41, +56] | +29% [+22, +36] |
| 0.5 V | 55% | +15% [+7, +22] | –4% [–12, +3] |
| 0.3 V (low-drop / ideal-diode passive) | 85% | +34% [+29, +39] | +20% [+15, +25] |
| 0.3 V | 70% | +9% [+4, +14] | –5% [–10, –0.3] |
| 0.3 V | 55% | –16% [–26, –7] | –30% [–40, –21] |

The fair comparison is against the *best* passive circuit, so a low-drop passive rectifier is a required baseline. Without it, judges will say you beat a weak reference.

**Revised research question (for you to reword):** At milliwatt scale, under irregular wave-like excitation, what combination of converter efficiency, controller power and rectifier drop makes an active power-electronic interface deliver more net energy than the best passive one?

**What stays from the blueprint:** the net-energy ledger, paired trials, locked test set, solver checks, and the COAST idea, reframed as an ablation. The adaptive scheduling layer adds at most about +9 points on top of the active converter, even with perfect wave knowledge. Report that as a finding, not a contribution.

**What to drop:** machine-learning controllers, the lower-arm sensor study as a headline (an AS5600 draws 1.5–6.5 mA, roughly 5–21 mW at 3.3 V, which is more than the rig harvests), and any ocean or data-center claims.

## Hardware: about $221 core, $526 for everything

The full priced parts list is in the Hardware BOM & Budget sheet (`sheets/Hardware_BOM___Budget.xlsx`). Prices were checked in November 2026; rows marked "Estimate" are commodity parts to re-price before ordering.

| Tier | What it buys | Cost |
|---|---|---|
| A: measurement credibility | 2× INA228 power monitors, Nordic PPK2 reference meter, 2× AS5600 angle sensors, base accelerometer, 2× Pico 2 loggers, resistor bank, MOSFETs, Schottky diodes, GT2 step-up, wiring/e-stop | $221.40 |
| B: active converter + control | STM32 NUCLEO-L031K6, H-bridge with current sense, supercapacitors | $32.71 |
| C: demo + repeatable forcing | BQ25570 harvesting EVM, OpenBuilds belt actuator + stepper/driver | $271.99 |

Three buying decisions matter more than the rest:

1. **The PPK2 (or any µA-capable meter) is not optional.** The whole question is whether electronics cost less than they save, and an INA228 alone cannot resolve microamp sleep currents.
2. **Don't buy the step-up pulleys until you measure Ke.** If your motor gives under about 0.5 V at typical swing speeds, the passive circuit harvests almost nothing and you need gearing or a higher-Ke motor.
3. **Only buy the linear actuator if your current slide can't replay the same irregular sequence.** Paired trials need identical forcing for every controller.

The H-bridge in tier B is a bench actuator for emulating a damper; a true low-power regenerative converter is a later build. Check with your adult sponsor before using any battery chemistry; supercapacitors keep the safety review simpler.

## Next four weeks

The first month turns the placeholders into measurements, so the simulator either matches your rig or gets fixed. Check with your adult sponsor and SRC on Form 7 and the safety forms before modifying the rig.

- ☐ **Week 1: measure the generator.** Winding resistance (multimeter, note temperature). Spin the shaft at known speeds (drill + tachometer or the REV encoder) and log open-circuit voltage to get Ke. Measure the bridge's diode drop at 1, 10 and 50 mA.
- ☐ **Week 1: measure the mechanics.** Link masses, lengths, center-of-mass positions. Run free-decay swings with the generator open and closed, to fit friction.
- ☐ **Week 2: update the simulator** with your numbers (default_params() in sim.py) and re-run tests.py, then experiments.py. Record whether the best fixed load and the break-even table change.
- ☐ **Week 2: fixed-load sweep on the real rig.** Same forcing, eight resistors, three repeats each. Compare measured energy vs simulated. This is your model-validation figure.
- ☐ **Week 3: build the passive baselines.** Standard Schottky bridge and a low-drop bridge, each with its best resistor.
- ☐ **Week 3–4: build the active interface.** H-bridge + current loop emulating c·ω damping. Measure converter efficiency and controller draw with the PPK2 at several power levels.
- ☐ **Week 4: first paired comparison.** Passive best vs active, identical forcing, randomized order, at least 10 sequences. Compare against the break-even table.

Go/no-go after week 2: if the simulator can't predict the fixed-load sweep within about 20%, fix the model before running any controller comparison.

## Limitations of this pilot

These results come from a model of a hypothetical rig, not your prototype, so treat them as hypotheses to test.

- **Placeholder parameters.** Masses, Ke, friction and diode drop are typical values, not measurements. The break-even table shows the conclusion flips with plausible changes.
- **Idealized converter.** Efficiency is a single constant in each direction; real converters lose more at low voltage and low power. No cold-start, switching ripple or current-loop dynamics are modeled.
- **Controller power is assumed** (0.25–0.3 mW for an MCU, 10 µW for a comparator). The PPK2 measurement replaces these.
- **Point masses and horizontal base motion only.** No link inertia distribution, tilt, or hinge backlash, and no buoy hydrodynamics. Bench forcing is "wave-like", not ocean waves.
- **Moderate sample sizes.** 30 dev and 60 test sequences (30 for sensitivity runs). That's enough for the large effects; the +1.2% within-swing result needs hardware confirmation.
- **Motion was mostly not chaotic at these forcing levels.** Individual RK4 and DOP853 runs agreed to 10⁻⁶, so generator damping kept the pendulum fairly regular. Claims about exploiting chaos aren't supported here.

**Code and data.** The simulator (sim.py), the verification tests (tests.py), the resistor-controller benchmark (experiments.py), the within-swing test (intracycle.py), the active-converter test (reactive.py) and the sensitivity run (reactive_sensitivity.py) are in `sim/`, along with raw results. Cite them as AI-generated code on Form 2A, and re-derive the equations yourselves before you rely on them.
