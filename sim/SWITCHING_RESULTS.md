# Switching interface: results (simulation, locked test seeds)

AI-generated analysis (Claude, Nov 28 2026). Disclose on Form 2A. Placeholder hardware numbers.

**What it is.** Passive diode bridge by default with the microcontroller asleep (5 µW assumed);
the active converter turns on only while a moving average of the generator voltage² says it will
pay for itself; hysteresis + 10 s minimum dwell; 50 µJ per switch. One threshold per controller
power, tuned on development seeds, tested on locked seeds 901–903 across the 25 ocean sea states.
"Oracle" = the best fixed choice for each record, picked with hindsight (an upper bound).

| Controller power | Mean net power: passive / always-active / switching / oracle (mW) | Switching vs oracle | Gain over always-active | Worst shortfall vs oracle: always-active → switching |
|---|---|---|---|---|
| 0.1 mW | 0.61 / 2.89 / 2.89 / 2.89 | 100 % | 0.0 % | 0.07 → 0.06 mW |
| 0.3 mW | 0.61 / 2.69 / 2.70 / 2.72 | 99 % | +0.4 % | 0.27 → 0.21 mW |
| 1.0 mW | 0.61 / 1.99 / 2.22 / 2.26 | 99 % | +11.7 % | 0.97 → 0.14 mW |

Paired tests (state level, Holm-corrected): switching beats always-passive at every controller
power (p < 0.02); it beats always-active at 0.3 mW (20 of 25 states, but by a tiny median
0.0025 mW) and is not significantly different at 1 mW (p = 0.14) even though the mean gain is
11.7 %, because the gain is concentrated in the gentle seas.

**What this means.** Switching is insurance: it gets essentially the hindsight-best result
without knowing the sea state in advance. It only matters when the controller's own power is a
real fraction of the harvest. With a ~0.1–0.3 mW controller, "always active" is already almost
optimal; at ~1 mW or in gentle seas, switching recovers most of what always-active throws away.
**So the measured controller power (PPK2) decides whether this feature matters.** Prior art:
sleep/wake and input-powered interfaces exist in circuit design; the new part here is the
system-level tuning against a hydrodynamic break-even map, tested in real seas.

Reproduce: `python3 tests_switching.py` (3 checks) and `python3 switching_campaign.py` (~8 min, 2 cores).
Figure: results/switching.png.
