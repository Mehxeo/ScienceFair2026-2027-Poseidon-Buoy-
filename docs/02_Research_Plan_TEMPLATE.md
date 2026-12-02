---
title: "Research Plan / Project Addendum — WRITTEN BY STUDENTS (template)"
---

# Research Plan / Project Addendum — student-written

**Read first.** This template follows the official Research Plan/Project Addendum instructions section by section. Every sentence must be written by you; AI may only review a finished draft (log it). Write the plan **before experimentation**. If anything changes before your affiliated fair, add an **addendum** below the original plan instead of rewriting it, and check whether the change needs SRC review first.

Your project falls under subject-specific item **4, "Hazardous chemicals, activities & devices"** (motorized slide, swinging mass, electrical supplies, soldering). Items 1–3 (human participants, vertebrate animals, biological agents) don't apply; say so in one line.

## a. Rationale

*Official:* a brief synopsis of the background that supports your research question or goal.

*Questions to answer in your own words:*

- What did last year's project find (simulation 3.47×, physical 2.23×)? What problem was left open?
- Why do small ocean sensors need better energy harvesting?
- What has prior work done (Fronc et al. 2026 and others in your Literature Tracker), and what's missing (hardware test, net-energy accounting, a fair passive baseline)?

## b. Research question(s), hypothesis(es), engineering goal(s), expected outcomes

*Questions:*

- What exactly are you testing? (Hint: when does an active interface beat the best passive circuit after paying for its own power?)
- What do you predict, and why? What result would prove you wrong?
- What's the engineering goal, with a number you can check?
- What outcomes do you expect from the simulator, and from the rig?
- What is the new variable compared with last year? (This also goes on Form 7.)

## c. Detailed plan

### List of materials

*Tip:* copy items and quantities from the **Hardware BOM & Budget** sheet (04 Hardware & CAD). Include software (Python, numba, CadQuery, MicroPython, Claude Code) and measuring tools (multimeter, Power Profiler Kit, scale, calipers).

### Procedures / methodology

*Questions:*

- How will you build and calibrate the rig (which quantities, which methods)?
- How will you check the simulator against the rig, and what counts as a match?
- Which simulation campaigns will you run, how many runs, and with which wave types? Where does the real ocean data come from?
- How will hardware trials work (paired sequences, randomized order, how many)?
- **Required:** which steps do *you* do, and which does a supervising adult do (for example, first power-up, soldering supervision, approving the e-stop test)?
- Where does each kind of data come from (logger files, simulator output, NOAA buoy records)?

### Risk and safety

*Questions (item 4 — hazardous activities & devices):*

- What's the risk assessment process, and who supervises? (Ask your SRC whether you need Form 3.)
- Hazards: moving slide (pinch), swinging 0.6 kg pendulum (impact), up to 24 V DC supplies, capacitors, soldering fumes and burns.
- Precautions for each: polycarbonate guard, e-stop that cuts motor power, padded stops, fuses, safety glasses, fume extraction, never running unattended.
- Safety data sheets you reviewed (solder, flux, any adhesives or epoxy for the magnets), and disposal of electronic waste and solder scraps.

### Data analysis

*Questions:*

- How will you calculate net energy (bus energy minus controller energy)?
- How will you compare settings (paired differences vs the best fixed load, 95% bootstrap confidence intervals)?
- How will you judge whether the simulator matches the rig (within 20%, same best load)?
- How will you decide whether a hardware result confirms the break-even prediction?

## d. Acknowledgements

*Official:* list everyone who supported the project and what they contributed. **If AI was used, document it with a prompt log or an explanation of which parts involved AI.**

*Tip:* list your adult sponsor, any mentor, and anyone who lent equipment. For AI, point to the **AI Use Log** sheet (01 Rules, Forms & AI Log) and summarize: Claude for the viability review, pilot simulator code, hardware research, CAD model and planning documents; Claude Code for simulation and firmware code. Keep this consistent with Form 2A.

## e. Bibliography

*Official:* major references from your literature review, properly listed and **verified**. AI for citations is discouraged because it invents false references.

*Tip:* use only sources you actually opened and read, from your Literature Tracker. Format them yourselves in one consistent style.

## Not applicable to this project

Write one line confirming that items 1–3 (human participants, vertebrate animals, potentially hazardous biological agents) do not apply.

## Addendum (only if the plan changes before the fair)

| Date | What changed | Why | SRC review needed? |
|---|---|---|---|
| | | | |

## Continuation summary (for Form 7)

| Component | Last year | This year |
|---|---|---|
| Title | | |
| Goal / purpose | | |
| Methodology | | |
| Variable studied | | |
| Other changes | | |
