# sEMG–VR Force Control

Thesis workspace for **Training and Personalized Calibration for sEMG-Based Force Control in Virtual Reality**.

Research focus: whether repeated practice with real-time feedback improves target-force control, and whether dynamometer-based personal calibration improves force prediction. This scaffold follows the local November 2026 assignment description; the original prediction pipeline and VR application still need to be imported.

## Start here

```bash
git clone https://github.com/nielspet04/semg-vr-force-control.git
cd semg-vr-force-control
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
python -m semg_vr.demo --config configs/demo.json --output results/demo-001
code .
```

Use Python 3.10 or newer (3.12 recommended). The demo uses only the Python standard library and synthetic signals: it checks the development workflow, **not** a working sEMG model, sensor connection, or VR implementation. It creates `samples.csv`, `metrics.json`, and `manifest.json` in an ignored run folder. See [setup](docs/setup.md) for Windows and VS Code help.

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

[Documentation index](docs/README.md) · [First tasks](docs/planning/roadmap.md) · [Contribution guide](CONTRIBUTING.md) · [Data handling](docs/data-management.md)

## Everyday workflow

1. Pull changes and create a short branch: `git switch -c feat/short-description`.
2. Put reusable Python logic in `src/semg_vr/`; notebooks import it rather than copy it.
3. Before a run, copy a configuration, assign an experiment ID, and record the plan. Keep generated files in a new `results/<run-id>/` folder.
4. Link run IDs and paper citation keys in lab notes, decisions, and thesis claims.
5. Run the tests, inspect `git diff --cached`, commit selected files, push, and open a pull request. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Public repository boundary

This repository is public. Commit code, synthetic examples, reviewed documentation, and authorized shareable figures. Keep participant data, identifying information, signed forms, recordings, credentials, licensed paper PDFs, vendor SDK binaries, model weights, and exports in approved storage. Templates describe the workflow; they are not approval to collect data. No project-wide license has been selected yet; agree permissions before importing third-party work or distributing the project under a license.
