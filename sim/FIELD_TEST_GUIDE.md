# Real-Water Field Test Guide: build, calibrate, deploy, analyse

AI-generated support material (Claude, Nov 2026). Disclose on Form 2A and in the AI Use Log.
This is an engineering guide, not your research plan: write the procedure and your success
criteria in your own words in the Research Plan **before** you collect field data.

## 1. What the field test proves
Last year everything was simulation or bench shaking. This year a real buoy floats in real waves
and is checked in three separate steps, so any mismatch points at one part of the model:

| Check | Compares | Tests |
|---|---|---|
| A. Sea state | wave height/period from the buoy's own motion vs the nearest NOAA buoy | the logger and the method |
| B. Hydrodynamics | measured hull rocking (pitch) vs the BEM prediction from the measured wave spectrum | Capytaine buoy model |
| C. Pendulum + generator | measured electrical energy and arm angles vs the model driven by the **measured** hinge motion | your pendulum/generator equations |

`field_analysis.py --selftest` runs all three on synthetic data made by the simulator: heading,
wave height (within 3 %), pitch (within 0.4 %), energy (within 0.2 %) and arm angles are all
recovered. So if the real data disagree, it is physics or hardware, not the analysis code.

## 2. Test ladder (do them in order)
1. **Bench** (rig): validate the pendulum/generator model (`validate_rig.py`).
2. **Pool or tank** (fresh water): decay tests (section 5) + paddle-made waves, 0.05–0.15 m.
   Measure heave/pitch periods and damping, and replace the assumed 5 % damping with your
   measured value.
3. **Calm lake or pond from a dock**: wind chop and boat wakes, tethered, attended.
4. **Chesapeake Bay or tidal Potomac from a pier**: short fetch-limited chop (about 2–4 s)
   suits a small buoy. Pick days with forecast significant wave height ≤ 0.4 m (model stays in
   its valid range) and record the nearest NOAA CBIBS buoy (buoybay.noaa.gov: Potomac,
   Gooses Reef, Annapolis, ...) over the same hours.
Always **tethered and attended**. Never leave the buoy moored unattended: that avoids navigation
hazards and permit requirements for unattended moored objects.

## 3. The test buoy (from `buoy_design.py`)
Recommended: **open-head 55-gal HDPE drum, draft 0.30 m, rigid keel 0.40 m below the bottom**.

| Quantity | Model value |
|---|---|
| Total floating mass | 77.9 kg (keel ballast ≈ 62 kg) |
| Metacentric height GM | 0.47 m (stable) |
| Heave / pitch natural period | 1.35 s / 1.54 s |
| Pendulum (fits inside) | m1 0.20 kg, m2 0.15 kg, l1 0.12 m, l2 0.10 m, hinge 0.20 m above waterline |
| Arm reach in bay seas | ≤ 0.22 m (inner radius 0.274 m): no wall strikes, no full rotations |
| Expected harvest, bay seas 0.2–1.0 m | ≈ 3–31 mW passive, ≈ 9–36 mW active (pinned single slightly higher than double) |

The lighter option (draft 0.25 m, keel 0.6 m, ≈ 65 kg) harvests about the same but rocks more
(up to ~70° in the biggest seas), outside the linear model's range.
*Open-head* (removable lid with bolt ring and gasket), not closed-head: you need to get the
pendulum inside. Keep the lid gasket clean, add a bead of removable sealant, and put the
electronics in their own sealed box in case water gets in anyway.

**Keel:** steel pipe bolted to a backing plate that clamps through the drum bottom with sealed
fender washers + marine sealant (or a strap cradle around the drum: no holes). Ballast plates
bolt to the bottom of the pipe **on the dock**, then the assembled buoy is lowered by two people
on a rope. Never carry 78 kg assembled.

**Trim to the waterline:** the model ignores the keel's own buoyancy (about 1 kg less effective
weight per 8 kg of steel) and its drag. Mark the 0.30 m waterline on the drum and add or remove
ballast in the pool until the mark sits at the water surface; record the final mass.

**Measure, do not assume:** weigh every part and record where it sits; the model takes the
parts list (`buoy_design.py`, `drum_design`). Then do an inclining test (section 5).

## 4. Logger (firmware: `firmware/poseidon_logger/poseidon_logger.ino`)
Not yet compiled here; build it in the Arduino IDE with the ESP32 board package and fix any
library-version messages before you rely on it.

| Part | Job |
|---|---|
| Adafruit Feather ESP32-S3 + Adalogger FeatherWing (microSD + RTC) | 100 Hz logging, timestamps |
| BNO085 9-DoF IMU at the **hinge** (x toward the waves, z up) | hull orientation + acceleration |
| AS5600 magnetic encoder on hinge 1 (optional second on the elbow) | arm angles: the strongest test |
| INA219 on the load side of the bridge | load voltage and current = harvested power |
| LiPo battery 2000+ mAh, sealed box, desiccant | power for several hours |

Get current prices from the supplier before ordering. Add these to the BOM sheet.

## 5. Calibration (pool, before any open water)
1. **Encoder zero:** buoy level and still, arm hanging: note `enc1_raw` (pass `--enc1-zero`).
   Swing the arm toward +x by hand: if the logged angle goes negative, use `--enc1-sign -1`.
2. **INA219:** bench supply + known resistor; logged V × I must match the multimeter within 2 %.
3. **IMU axes:** tilt the buoy toward the waves (+x): pitch must come out positive.
4. **Inclining test (GM):** move a known mass w a known distance d across the deck, measure the
   steady tilt θ: GM = w·d / (m_total · tanθ). Compare with 0.47 m.
5. **Decay tests:** push the buoy down 5 cm and release (heave); tilt 10° and release (pitch).
   Fit the period and log decrement δ: damping ratio ζ = δ / √(4π² + δ²). Put the measured ζ
   into `buoy_params(visc_zeta=...)` instead of the assumed 0.05 and re-run.

## 6. Deployment protocol (per session)
- Before: forecast check (cancel for small-craft advisory, thunder, Hs > 0.4 m), permission from
  the dock/pier/park owner, Form 3 signed, supervisor present, PFDs on everyone on the dock.
- Start logger on land, press the marker button 3 times, note the time.
- **Alternate conditions in short blocks** (for example 10 min double, 10 min single with the
  elbow pinned, repeat ×3: ABABAB). Waves change over an hour; alternating makes the comparison
  paired, the same way the simulations are paired. Press the marker button at every switch.
- Same for passive vs active interface if your converter is ready.
- Log by hand: times, CBIBS Hs/Tp, wind, tide, anything odd (boat wakes!), photos.
- After: rinse with fresh water, open, dry, check for leaks, back up the SD card the same day.

## 7. Analysis
    python3 field_analysis.py LOG003.CSV --R 32.4 --design-index 1 --config double --t0 120 --t1 720
Output (`results/field/LOG003.json`): sea state, 2-D check (roll/pitch), pitch measured vs
predicted, energy measured vs predicted, arm-angle statistics, no-output time. Collect every
block into a table and use `stats_tools.paired_compare` for double vs single and active vs
passive (pairs = neighbouring blocks).

## 8. Safety and rules checklist
- ISEF: Risk Assessment **Form 3** before any field work (work near water is above everyday
  risk), plus a Designated Supervisor on site. Field work is listed on the Student Checklist (1A).
- Never enter the water in the bay; pool work follows pool rules with a lifeguard/adult present.
- Two-person lifts; assemble ballast at the water's edge.
- LiPo: protected cell, fused, in a sealed box; never charge inside the drum.
- Permissions: marina/pier owner, park rules (e.g. National Park Service sites on the Potomac,
  Virginia state parks). Ask whoever controls the site, in writing. This is not legal advice.
- No unattended deployment, no anchoring in channels, bright float + flag on the tether.

## 9. Decide before you collect (put it in the Research Plan)
Write down, in your own words, what result would count as the model being validated (for example
an energy ratio range, a CCC threshold), and what result would falsify the main hypothesis. Judges
trust criteria that were fixed before the data existed.
