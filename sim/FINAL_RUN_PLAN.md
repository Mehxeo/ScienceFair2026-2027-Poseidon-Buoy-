# Final simulation run plan: how many runs, and why

Support document (AI-assisted, Claude, Dec 1 2026). Sizes come from the measured scatter in the pilot data, not from a round number. Re-check them if the measured hardware changes the scatter a lot.

## The short answer

About **100,000 individual simulation runs** in the final campaign (roughly 14 CPU-hours), split into experiments sized for the precision each question needs. (The statistical minimum for the precision target was ~83,000; the students chose 100,000, and the extra runs went to the main ocean and switching campaigns, where they tighten the absolute power numbers.) One command runs everything with all the safety steps:

```bash
cd sim
python3 run_plan.py --stage final        # after data/rig_params.json holds your measured hardware values
```

## Why not just "10,000 runs"?

Judges ask: *why that many?* The right answer is a precision target.

| What we measure | Scatter between random wave records (pilot data) | What that means |
|---|---|---|
| Double vs single, same waves (a ratio) | SD of the log-ratio = 0.002 | The comparison is already precise to ~1% with 3 records per sea state. Paired design: both arms see identical waves, so the wave luck cancels. |
| Absolute power of one configuration | ~13% (active), ~35% (passive, near the diode threshold) | Needs many records to pin down. ±10% at 95% confidence needs ~23 records of 300 s or ~12 of 600 s per sea state; ±5% needs ~46 of 600 s. |

So more runs barely change the **conclusions** (the comparisons). They make the **absolute power numbers** tighter. The plan below gives about ±6.5% (95% CI) on absolute active power per sea state (30 records × 600 s), and adds an uncertainty analysis, which matters more than raw run count. Precision grows only with the square root of the number of runs: going from 20 to 30 records per state improves ±8% to ±6.5%.

## The final campaign

| Experiment | Question | Size | Individual runs | CPU-hours (est.) |
|---|---|---|---|---|
| ocean_campaign | H1–H5 on 25 sea states | 5 dev + 30 test seeds per state, 600 s each, 41 configurations | 35,875 | 6.2 |
| switching_campaign | Switching vs fixed interfaces | 5 dev + 15 test seeds, 600 s, 38 configurations | 19,000 | 3.3 |
| uncertainty | Do H1–H4 survive measurement error in the hardware numbers? | 200 parameter draws × 50 dev records × 4 configurations (dev seeds only) | 40,000 | 3.4 |
| regime_map | When does the second joint help? | 7 levels × 30 seeds × 2 configurations | 420 | <0.1 |
| buoy_design | Drum buoy expected power and motion | 3 designs × 21 sea-state cases × 8 seeds × 20 settings | ~3,400 | 0.5 |
| freq_response | Resonance, up/down sweeps | 27 frequencies × 2 directions × 2 configurations + ocean | ~150 | 0.2 |
| **Total** | | | **~99,000** | **~14** |

Wall-clock time ≈ CPU-hours ÷ cores: about 2 h on 8 cores, 3.5 h on 4, 7 h on 2 (Colab's free CPU). Check the cores with `nproc`.

Why these choices:
- **Dev seeds 2 → 5:** the one resistor/damping setting is tuned on more varied waves, so it's less likely to suit only the dev records. The pilot showed no overfitting (the frozen setting was also best on test in 4/4 cases); more dev seeds make that stronger.
- **600 s runs:** halve the scatter per record compared with 300 s, and are long enough that the start-up transient (first 10 s) is negligible.
- **Uncertainty on dev seeds only:** keeps the locked test set untouched. It reports how often each conclusion holds when masses, lengths, friction, Ke, winding resistance, diode drop, converter efficiency and controller power vary by their measurement error.
- **The sea-state grid stays the same** (35 combinations, 10 excluded as too steep for linear theory). Changing the grid after seeing results would be fishing.

## When to run it

1. **Now, optional:** `python3 run_plan.py --stage pilot` (~1 h on 2 cores) to rehearse on placeholder numbers. Results are labelled PLACEHOLDER.
2. **After the bench rig is measured** (`data/rig_params.json` filled from the template, including the "sd" uncertainties): `python3 run_plan.py --stage final`. **Run it once.** If you change the code afterwards, rerun the whole final stage and keep both (the archive does this automatically). Never rerun only to get a nicer number.
3. `--stage final --allow-placeholder` exists for practising the full-size run, but its outputs are labelled PLACEHOLDER and must not be reported as final.

## What the run plan does automatically

Refuses `final` while hardware numbers are placeholders → runs all 42 checks (stops on any failure) → archives current results → runs each experiment and checks its outputs are new → figures, visualizer, rig setpoints → independent data review → results database → manifest with package versions, cores, commands, durations, exit codes.

## Prompt for Claude Code (cloud or laptop)

> Read CLAUDE.md, sim/AGENT_BRIEF.md and sim/FINAL_RUN_PLAN.md. Then from sim/: run `nproc`, install requirements, and run `python3 run_plan.py --stage pilot` (or `--stage final` if data/rig_params.json exists). When it finishes, do AGENT_BRIEF step 7 (compare with the archived results and explain every change over 5%), then give me the section 10 report. Commit the results and push. Do not change any code or settings without asking me first.

If a cloud session might stop before ~14 CPU-hours finish, run the experiments one at a time (the commands are in `run_plan.py` PLANS["final"]) and commit after each one.
