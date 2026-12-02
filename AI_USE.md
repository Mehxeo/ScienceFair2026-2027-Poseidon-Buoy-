# AI use in this repository

This file is a factual record for ISEF Form 2A, the AI Use Log (`sheets/AI_Use_Log.xlsx`) and Hack Club reviewers. Students: keep it accurate as the project changes.

## Produced with AI assistance (Claude, Anthropic, Nov 19 – Dec 1, 2026)

- **Simulation code** in `sim/`: models, campaigns, statistics, verification tests, Colab notebook, results exporter, data review. It's verified by 41 automatic checks (`run_all.py --quick`): energy conservation and energy audits, normal-mode periods vs theory, hydrostatics vs mesh, long-wave limits, mesh and time-step convergence, statistical self-tests, and synthetic round-trip tests of the field pipeline.
- **Logger firmware** (`sim/firmware/`): an AI-written first draft, not yet compiled or tested on hardware.
- **CAD of the bench rig** (`cad/`): AI-written CadQuery model.
- **Support documents** in `docs/`, `sim/*.md`, `fabricate/`: methods descriptions, guides, checklists, plans and literature lists (the students read every source before citing it).
- **All simulation results and figures** in `sim/results/`.

## Not produced by AI (ISEF rule)

The research plan, abstract, poster, paper, project title, conclusions and citations are the students' own work. Measured data (rig trials, calibration, field logs) are recorded by the students and never generated or edited by AI.

## How the students use the AI-written parts

They re-derive the equations, run and understand every test, and can explain each model choice; see the teaching phases in `docs/03_Claude_Code_Prompt_Library.md`.
