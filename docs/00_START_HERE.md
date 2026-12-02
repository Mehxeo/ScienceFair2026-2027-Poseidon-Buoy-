---
title: "00 START HERE — Poseidon Control, ISEF 2027 (updated Nov 27)"
---

# Start here

This folder holds everything for the Poseidon Control continuation project, from paperwork to the judging interview. **Read "Path to a Top Award" (this folder) first**: it says what changed this week and what to do next. The Master Timeline sheet says what to do each week.

**Key dates (checked November 2026):**

| Date | What |
|---|---|
| Before any new experiments | Forms 1, 1A, 1B and 7 signed (Form 1 must be dated before your start date on 1A); Form 3 risk assessment before any field (water) testing |
| Your regional fair (look it up on Find-a-Fair) | Qualifying round, usually Feb–Mar |
| April 12, 2027 | Last day any ISEF-affiliated fair can be held |
| May 8–14, 2027 | Regeneron ISEF 2027, Los Angeles Convention Center |

Sources: Society for Science [Affiliated Fair Network](https://www.societyforscience.org/isef/affiliated-fair-network/) and [Grand Award judging](https://www.societyforscience.org/isef/grand-award) pages; [Overview of Forms and Dates](https://www.societyforscience.org/isef/overview-of-forms-and-dates/).

## What changed on Nov 27 (important)

1. **Ocean simulation added:** buoy hydrodynamics (Capytaine boundary-element model), real sea states, 18 automatic physics checks.
2. **Last year's headline did not reproduce.** With identical hardware (elbow pinned vs free), the double pendulum does *not* beat the single one in realistic seas; it only pulls ahead when the arms whirl in violent shaking. Read "Findings + Audit of 2026 Poster Claims" before planning the poster.
3. **Active vs passive conversion is the strong result:** active wins in 20 of 25 ocean sea states with a 0.3 mW controller.
4. **New switching interface:** it runs active conversion only when that pays off (results in "Switching interface results", folder 03).
5. **Real-water test planned:** a 55-gallon-drum buoy with a logger, tested in a pool, then a lake, then the Chesapeake Bay (folder 07).

## What's in each folder

| Folder | What's inside | Use it when |
|---|---|---|
| Path to a Top Award (this folder) | Where the project stands against judging criteria, what's new vs published work, prioritized actions | Now |
| Master Timeline (sheet, this folder) | Week-by-week plan to May | Every week |
| 01 Rules, Forms & AI Log | Forms checklist (now includes Form 3 for field work), AI rules guide, AI use log | Now, and every time you use AI |
| 02 Research Plan & Literature | Your research plan template (you write it), literature tracker (updated with real papers to read) | December |
| 03 Simulation & Claude Code | Code (poseidon_sim_v5), methods, findings + audit, switching results, figures, visualizer, CLAUDE.md, prompt library | December–February |
| 04 Hardware & CAD | Parts budget (now includes the field buoy + logger), rig build tutorial, calibration log, CAD | December–January |
| 05 Experiments & Data | Trial log, rig validation sheet, lab notebook template, raw data folder | January–March |
| 06 Fair Prep | Poster/abstract/display checklist, judge interview prep (updated) | February–May |
| 07 Real-Water Field Test | Field test guide, logger firmware, buoy design study | January–March |

**Online links (open in Claude):**

- Ocean simulation visualizer (for judges): https://claude.ai/artifact/78JMdfnTHPCdjkDW3E24Eg
- Interactive 3D model of the rig: https://claude.ai/artifact/Wja143tSnrVf4uP1DQhTTT
- Build tutorial (live version): https://claude.ai/artifact/FYBRRKpR2tTzz5aosSgZFj
- *Superseded:* the Nov 22 viability assessment and simulation plan describe the early bench-only pilot. Use the Findings doc and Methods doc in folder 03 instead.

## The project in three sentences

Last year's prototype claimed a double pendulum harvests far more than a single one; this year tests that claim fairly and asks *when an active power-electronic interface delivers more net energy than a passive circuit, after paying for its own electronics*. A verified ocean simulator (buoy hydrodynamics + pendulum + generator) makes predictions; the bench rig and a real floating buoy test them. The research question and conclusions are yours to write.

## The six rules that matter most

1. **Paperwork before experiments.** Forms 1, 1A, 1B and 7 signed before new data; Form 3 + a designated supervisor before any work near water.
2. **AI never writes your research plan, abstract, poster or citations.** It can help with code, research and checking your drafts. Log every use in the AI Use Log.
3. **Measure before trusting the simulator.** Every simulator number is a placeholder until calibration.
4. **Lock the test set.** Tune on development data only; run the final test once.
5. **Write your success criteria before collecting field data.**
6. **Keep everything.** Raw data, failed runs, the unfiltered first ocean run, dates. Judges reward honest negative results.

## Who does what (fill in)

| Role | Name | Responsibilities |
|---|---|---|
| Student 1 | | |
| Student 2 | | |
| Adult sponsor | | Signs Forms 1 and 2A, approves safety |
| Designated supervisor (field work) | | On site for every water test (Form 3) |
| Mentor / qualified scientist (if any) | | |
