# Poseidon Control: ISEF 2027 continuation project

**Students:** Utsav Das, Ishaan Tej Nandamudi · **School:** Chantilly High School, Virginia · **Adult sponsor:** Mrs. Wells
**Continues:** EGSD020T (ISEF 2026, Third Award): a double-pendulum wave energy harvester.

> Private research repository. Everything from the project's Google Drive folder ("POSEIDON CONTROL — ISEF 2027") as of Dec 1, 2026, plus all simulation code and data.
> The research plan, abstract, poster, paper and conclusions are written by the students (ISEF rule). This repo holds the tools, data and supporting documents. See `AI_USE.md`.

## What's here

| Folder | Contents |
|---|---|
| `sim/` | The simulator and every result: ocean model (Capytaine BEM buoy + JONSWAP seas + double pendulum + generator), switching interface, campaigns, statistics, field-test analysis, rig validation, logger firmware, Colab notebook, results database, judge visualizer. **Start with `sim/AGENT_BRIEF.md` and `sim/METHODS_OCEAN.md`.** |
| `sim/results/` | All simulation outputs (JSON/CSV/PNG), including superseded runs kept on purpose (`*_v0_*`, `*_v1_*`). |
| `sim/results/database/` | The tidy results database (xlsx + one CSV per table, data dictionary, provenance). |
| `docs/` | Planning and support documents: START HERE, Path to a Top Award, judge prep, Claude Code prompt library, research plan template (students fill), lab notebook template, AI rules guide, poster checklist, rig build tutorial. `docs/superseded/` holds the Nov 19–22 bench-only pilot documents. |
| `sheets/` | All project spreadsheets (timeline, forms checklist, AI use log, literature tracker, BOM, calibration log, trial log, run tracker, results database); `sheets/csv/` has readable CSV copies of every tab. |
| `cad/` | CadQuery source for the bench rig (`rig.py`), STEP/GLB exports, renders, and the self-contained 3D viewer (`cad/site/index_inline.html`). |
| `fabricate/` | Hack Club Fabricate grant kit and field-buoy BOM (Tier 2/Tier 3 carts). |

Key findings and documents (inside `sim/`): `FINDINGS_AND_2026_CLAIMS_AUDIT.md`, `SWITCHING_RESULTS.md`, `FIELD_TEST_GUIDE.md`, `METHODS_OCEAN.md`.

## Quick start

```bash
cd sim
pip install -r requirements.txt
python3 run_all.py --quick     # 41 checks, all must say PASS (~5-10 min)
python3 run_all.py             # every campaign (~1 h on 2 cores)
python3 export_results.py      # rebuild the results database
```

Or open `sim/Poseidon_Colab.ipynb` in Google Colab. Measured hardware values go in `sim/data/rig_params.json` (template next to it); until then every simulation result is labeled PLACEHOLDER.

## Status (Dec 1, 2026)

- Simulation: verified (41 automatic checks) and run on placeholder hardware numbers.
- Bench rig: being built; calibration pending.
- Field buoy: designed (55-gal drum), parts list ready; logger firmware written but not yet compiled.
- Research plan: to be written by the students.
