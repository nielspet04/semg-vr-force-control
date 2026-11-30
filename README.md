# sEMG–VR Force Control

Thesis workspace for **Training and Personalized Calibration for sEMG-Based Force Control in Virtual Reality**.

Research focus: whether repeated practice with real-time feedback improves target-force control, and whether dynamometer-based personal calibration improves force prediction. This scaffold follows the local November 2026 assignment description. A [frozen baseline CNN loader](src/semg_vr/models/README.md) is implemented; the complete original prediction pipeline and VR application still need to be imported.

## Start here

The working checkout is `~/Documents/semg-vr-force-control`. The previous Thesis workspace is retained as an archive. See the [migration inventory](docs/migration/README.md) for selected imports, ignored local reference material, and exclusions.

```bash
cd ~/Documents/semg-vr-force-control
open -a "Visual Studio Code" .
```

Begin with the [pipeline plan](docs/planning/hand-dynamometer-pipeline-plan.md), [assignment documents](docs/assignment/README.md), [literature notes](literature/README.md), and [roadmap](docs/planning/roadmap.md). The previous synthetic demo/tests were removed in the repository cleanup; do not rely on old demo/install instructions as proof of a runnable pipeline. Python/VR implementation still needs importing. Legacy CI/editor tasks may still reference the removed starter code.

For the optional migrated Gantt/poster generators, install `docs/requirements.txt` into a Python environment; see their adjacent guides. This does not install a working ML pipeline.

## Where things belong

```text
src/semg_vr/       Python acquisition, processing, calibration, models, runtime, analysis
apps/vr/          Future VR application; engine/version chosen during baseline handover
firmware/         Device code, if custom hardware needs it
configs/          Versioned run, calibration, and task settings
scripts/          Small command-line utilities
tests/            Automated checks and synthetic fixtures
notebooks/        Numbered exploratory analyses
experiments/      Run registry and experiment records
data/             Local raw, interim, processed, and external data (ignored)
models/           Local checkpoints and metadata (weights ignored)
results/          Local generated results (ignored)
docs/             Architecture, setup, hardware, protocols, study, decisions, planning
literature/       Bibliography, paper notes, search log, reading matrix
ideas/            Research and interaction ideas, with status and evidence
lab-notebook/     Dated lab notes and meeting notes
writing/          Thesis source, chapters, appendices, curated figures, tables
presentations/    Midterm, poster, and defence source material
assets/           Shareable diagrams and design source
templates/        Reusable paper, experiment, meeting, decision, and idea templates
.github/          Continuous integration and issue/PR templates
.vscode/          Shared editor tasks and debugger configuration
```

[Documentation index](docs/README.md) · [First tasks](docs/planning/roadmap.md) · [Contribution guide](CONTRIBUTING.md) · [Local reference policy](docs/local-reference/README.md)

## Everyday workflow

1. Pull changes and create a short branch: `git switch -c feat/short-description`.
2. Put reusable Python logic in `src/semg_vr/`; notebooks import it rather than copy it.
3. Before a run, copy a configuration, assign an experiment ID, and record the plan. Keep generated files in a new `results/<run-id>/` folder.
4. Link run IDs and paper citation keys in lab notes, decisions, and thesis claims.
5. Run the checks relevant to the implemented files, inspect `git diff --cached`, commit selected files, push, and open a pull request. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Public repository boundary

This repository is public. Commit code, synthetic examples, reviewed documentation, and authorized shareable figures. Keep participant data, identifying information, signed forms, recordings, credentials, licensed paper PDFs, vendor SDK binaries, model weights, and exports in approved storage. Templates describe the workflow; they are not approval to collect data. No project-wide license has been selected yet; agree permissions before importing third-party work or distributing the project under a license.
