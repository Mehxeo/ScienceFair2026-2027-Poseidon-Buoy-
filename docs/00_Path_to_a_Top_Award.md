---
title: "Path to a Top Award — where the project stands and what to do next (Nov 28)"
---

# Path to a top award

AI-written planning support (Claude, Nov 28 2026). Disclose on Form 2A. The research question, plan, conclusions, poster and paper stay yours.

## 1. How the top awards actually work

- The George D. Yancopoulos Innovator Award ($100,000) and the two Regeneron Young Scientist Awards ($75,000) are chosen **only from the 1st Award winners of the 22 categories**. So the real target is **1st Award in your category**; the top-award conversation only starts there.
- Yancopoulos looks for outstanding, innovative research and its potential impact on the world. Young Scientist looks for innovation and *authentic research practices* on challenging questions.
- For continuation projects, judges evaluate **only this year's work** (they read Form 7 to see what is new). Last year's Third Award does not carry over; this year must stand alone.
- The interview carries the most weight. Judges test your understanding of the basic science, your interpretation, the limitations, and whether **every team member** contributed and understands the project.

Sources: [Grand Awards](https://www.societyforscience.org/isef/grand-awards/), [Grand Award Judging Criteria](https://www.societyforscience.org/isef/grand-award/criteria/).

## 2. Honest scorecard (engineering criteria)

| Criterion | Where you are now | What moves it up |
|---|---|---|
| Research problem: clear need, criteria, constraints, contribution to the field | Strong need (power for small ocean sensors); question not yet fixed | Pick ONE primary question (section 4) and state measurable success criteria before data |
| Design & methodology | Very strong on paper: verified model (18 physics checks + 5 field-pipeline checks), locked test seeds, paired statistics | Replace placeholder parameters with measured ones; uncertainty analysis |
| Execution: construction & testing in multiple conditions | **Weakest today: no measured data yet** | Rig validation + pool + lake + bay tests with the real buoy |
| Creativity / originality | Medium: pendulum buoys, double-pendulum harvesters and sleep/wake circuits all exist | The fair-control test of "double beats single" and the measured break-even/switching result are the original parts |
| Presentation (poster + interview) | Unknown; risk: a lot of the code was AI-written | Both of you must be able to derive, explain and defend every model and choice without notes |

## 3. What is already published (read these: Literature Tracker)

| Prior work | What it did | What it leaves open |
|---|---|---|
| PeWEC (Politecnico di Torino) | Large internal-pendulum wave energy converter, scale models, control | Not small sensor buoys; not double vs single |
| UPC drifter harvesters (Carandell et al.) | Small double-pendulum harvester for drifters, sea tests (0.18 mW mean), fast MPPT | No identical-hardware single-pendulum control; no net-energy break-even |
| PNNL Arctic buoys (2026) | Pendulum-driven buoys tested at sea (e.g. 37 mW 10-min average at Hs 0.42 m) | Benchmark for your drum buoy (your model predicts the same order of magnitude) |
| Patent EP 4229292 / US 12123389 | Claims a double pendulum beats a single one of the same weight and arm length (sinusoidal pitch, 0.23 Hz, 8°) | A fair test in realistic seas; your model says it only holds in the whirling regime |
| Double-mass / double-pendulum harvesters (Cai et al. 2025, Li et al. 2023) | Broadband / tuning claims | Same question: broadband compared with what control? |
| Sleep/wake and input-powered interface circuits | Turn electronics off when input is too small | Not tuned to a hydrodynamic break-even map or tested in real seas |

## 4. Candidate primary questions (you choose)

- **A. "Does a second pendulum joint actually help a small wave-powered buoy?"** Identical hardware (elbow pinned vs free), simulation predicts a crossover only at violent excitation; test the prediction on the rig and in real water. Falsifiable, directly checks your own 2026 result and a patent claim. Strong for "authentic research practices".
- **B. "When does active power conversion pay for itself?"** Break-even map plus the switching interface, with measured controller power. Strong engineering story; its importance depends on the measured controller power (see the switching results doc).
- **C. A combined theme** where both extra complexity choices are tested on whether they pay for themselves. Broader, but more work; only if you have time for both experiments.

Whatever you pick: write the predictions and success criteria into the research plan **before** collecting the final data.

## 5. Ranked actions (highest impact first)

1. **Get real data.** Rig validation (Gate 1), then pool, lake and bay sessions with the drum buoy. Execution is your weakest criterion and the one judges weigh most heavily after the interview.
2. **Measure the controller's power and the converter's efficiency** (PPK2). They are the biggest assumptions in the break-even and switching results.
3. **Find a mentor or wave-tank access.** Candidates to email yourselves: the Stevens Institute pendulum-WEC group (Davidson Lab), PNNL's marine energy team (Arctic buoy authors), UPC's drifter-harvester group, Politecnico di Torino's MOREnergy Lab, nearby university ocean/mechanical engineering labs. Even one video call to review your plan helps.
4. **Pre-register** predictions and pass/fail criteria in the research plan.
5. **Own the literature.** Each of you reads at least 4 of the core papers and can say how your work differs.
6. **Uncertainty analysis** with measured error bars (prompt L2): do the conclusions survive?
7. **Own the code.** Work through prompts K1–K2 until you can derive the equations, explain BEM, and run every test yourselves. Expect: "Which parts did AI write, and how do you know they're right?" Your answer is the verification tests, which you should be able to explain.
8. **Presentation:** one question, one headline figure, the visualizer as a demo, limitations stated before judges find them, the 2026 correction told as a strength.
9. **Integrity:** keep the AI Use Log complete; Form 2A must match it.

## 6. What was changed in the project on Nov 26–28

- Ocean simulation (buoy hydrodynamics, real sea states), verified.
- Fair single-vs-double comparison; frequency sweeps; regime map; audit of the 2026 claims.
- Paired statistics; rig-validation, rig-replay and field-analysis tools; logger firmware; drum buoy design; field test guide.
- Switching interface + campaign; literature/novelty check; this plan; updated timeline, BOM (+ field parts), forms checklist (Form 3), literature tracker (real papers), run tracker, judge prep, CLAUDE.md, prompt library.

## 7. Realistic expectations

A category Grand Award is realistic if the field data come in and you can defend everything. 1st in category is possible with strong measured results and an excellent interview. The top awards are a long shot for any project. The work that raises your odds now is mostly yours: measurements, the question, and understanding.
