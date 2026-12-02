---
title: "Fabricate (Hack Club) application kit: Poseidon field buoy"
---

# Fabricate application kit: Poseidon field buoy

Prepared Dec 1, 2026 as research support (Claude). **You write the project description, README text and every journal entry yourselves.** Hack Club programs reject AI-written journals, and reviewers will ask you to explain your design and code. This kit gives you the facts, numbers and plan to write from.

## 0. Read these Fabricate pages yourself before submitting

I could only read the Overview you pasted; the other Fabricate pages load with JavaScript and I couldn't see them. Open and check, at minimum: **Getting started, Journaling your progress, Submitting, What is shipping, FAQ**. Things to confirm there:

- Exactly what a project submission needs (repo contents, BOM format, CAD/PCB files, photos).
- The AI policy. Hack Club's sister programs (Macondo, Twisted) say AI-written journals are grounds for rejection, AI-generated art doesn't count, and AI-assisted code is OK only if you understand and have polished it.
- Where grant money may be spent (online vendors only? hardware stores? used items?), and whether tax and shipping must fit inside the grant (in other Hack Club programs they must).
- Team rules: you and Ishaan both journaling, and how a team grant is split.
- Whether "double-dipping" with other Hack Club programs is banned (ISEF isn't a Hack Club program, so it shouldn't matter, but check).

From the Overview you pasted:
- Tiers are judged on effort and polish, not part cost. 10 scraps = $5.
- Tier 2 = 500 scraps, max grant $250, ~34-66 h. Tier 3 = 250 scraps, max $125, ~17-33 h.
- The project must be original and shipped: public, open source, with regular journaling.
- The 50% bonus scraps until Dec 31 can't go toward the grant; they're saved for the build.

## 1. Which tier to aim for

| | Tier 3 ($125 max) | Tier 2 ($250 max) |
|---|---|---|
| What the grant buys | The instrumented logger: ESP32-S3 Feather, BNO085, INA219, AS5600, Adalogger, SD, LiPo, bridge + loads | Everything in Tier 3 + generator motor, bearings, pendulum arms, **your own carrier PCB**, keel ballast concrete, sealant |
| Cart incl. ~6% tax + shipping | ≈ $124 | ≈ $242 |
| You cover / borrow | ≈ $231 (motor, pendulum hardware, drum, keel, box, tether) | ≈ $120 (used drum, keel pipe, electronics box, tether) |
| Design work that justifies it | Buoy + pendulum CAD, logger wiring, firmware, test plan | All of Tier 3 **plus** a custom KiCad carrier PCB, full assembly CAD with a fit check, a hull ballast/stability calculation, waterproofing design, documented pool test |

**Recommendation: aim for Tier 2.** It's realistic only if the PCB and CAD are genuinely your own work: you draw them, and you journal the decisions. A new drum is $127.42 at Home Depot; a used food-grade open-head drum locally is much cheaper. Prices: see the BOM sheet (VERIFIED vs ESTIMATE column). Re-check every ESTIMATE before you submit.

## 2. What you must design yourselves (this is what earns the tier)

1. **Carrier PCB (KiCad, free).** One board that the Feather plugs into, with:
   - STEMMA QT/JST connectors for the BNO085, INA219 and AS5600;
   - a footprint for the Schottky bridge;
   - a switchable load-resistor bank (jumpers or DIP switch);
   - a screw terminal for the generator;
   - the battery connector and a power switch;
   - a marker button;
   - mounting holes sized for the IP67 box.

   Journal why you chose each part and the trace widths. Order from JLCPCB/PCBWay.
2. **Mechanical CAD (Onshape or Fusion, free for students).** The drum (inner Ø ≈ 0.57 m), lid, pendulum frame and hinge blocks, the small double pendulum (upper arm 0.12 m, lower arm 0.10 m), the electronics box mount, the keel and its backing plate. Include a fit check showing the arms can swing a full circle without hitting the wall (reach 0.22 m vs inner radius ≈ 0.27 m).
3. **Hand calculations you can show:**
   - **Ballast:** the drum floats 0.30 m deep at ≈ 78 kg total, so the ballast is ≈ 62 kg.
   - **Stability:** the center of gravity must sit low enough that GM > 0. The simulation predicts GM ≈ 0.47 m.
   - **Why the waterline matters:** in fresh vs brackish water the same buoy floats at slightly different depths.
4. **Firmware.** Start from `firmware/poseidon_logger.ino` in the code zip, but it's AI-written and not yet compiled. Compile it, fix it, test it, and change it for your PCB's pinout. Journal what you changed and why.
5. **Test plan:** bench test, then a pool test (tilt test, bob test, paddle waves), then a tethered lake or bay test, as in the Field Test Guide (Drive folder 07).

## 3. Facts to write your project description from (put them in your own words)

- **Problem:** small ocean sensors run on batteries or solar and die. A buoy that harvests its own wave energy could run them longer.
- **What it is:** a sealed floating drum with a small double pendulum inside. Waves rock the drum, the pendulum swings, and a small generator turns the swing into electricity. A logger records the drum's motion, the arm angles and the power produced.
- **What's original:**
  - it's a sealed internal pendulum, so there are no moving parts exposed to seawater;
  - the same hardware can be tested as a single pendulum by pinning the elbow, which makes a fair comparison;
  - you measure the actual electrical output, and compare it with your own ocean simulation.
- **Expected numbers (SIMULATION, placeholder hardware; say so):** about 3–31 mW passive and 9–36 mW with an active converter, in Chesapeake Bay chop of 0.2–1.0 m waves. For comparison, PNNL's Arctic pendulum buoy measured a 37 mW ten-minute average in 0.42 m waves (same order of magnitude).
- **Safety:** always tethered and attended, life jackets, an adult on site, written permission from the dock or pier owner, cancel if there's a small-craft advisory.
- **Where it fits:** it's the real-water prototype for your ISEF 2027 continuation project.

## 4. Repo checklist (public GitHub)

```
poseidon-buoy/
  README.md        <- your words: what, why, photos/renders, how to build, results, AI disclosure
  BOM.csv          <- from the BOM sheet (item, qty, unit price, link)
  JOURNAL.md       <- or Fabricate's journal: your entries, your photos, hours
  cad/             <- Onshape/Fusion link + STEP exports + renders
  pcb/             <- KiCad project, schematic PDF, Gerbers, PCB render
  firmware/        <- logger code (state what was AI-assisted)
  sim/             <- optional: the simulator (state that it was AI-assisted)
  test/            <- test plan, pool/field data as you collect it
```

Suggested README section to write yourselves: "**AI use:** the simulator and the first draft of the logger firmware were written with AI assistance (Claude) and verified with automated tests; the CAD, PCB, build and journal are our own work." Change it to match what's actually true.

## 5. Journaling (your words; a few notes on what to capture)

For each session, write: what you worked on, a photo or screenshot, a decision and why you made it, what went wrong, and the hours. Good things to journal:
- choosing the drum, and why it must be open-head;
- working out the ballast mass by hand;
- the pendulum fit check in CAD;
- the PCB schematic decisions;
- the first logger bring-up, and every leak or failure in the pool;
- comparing your measured power with the simulation's prediction.

Don't log time you didn't spend, and don't paste AI text into the journal.

## 6. Before you hit submit

- [ ] Read Fabricate's Submitting and Journaling pages, and fix anything this kit got wrong.
- [ ] Re-check every ESTIMATE price; the cart incl. tax + shipping fits the tier.
- [ ] Repo is public, with CAD, PCB, BOM, README and photos/renders.
- [ ] Both team members have journaled their own work.
- [ ] AI use is stated honestly in the README.
- [ ] Ask in the Fabricate Slack channel whether your tier guess looks right before you submit.
