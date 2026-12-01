# Agent guide

## Code changes require explicit permission

- Never create, edit, delete, rename, or otherwise change code unless the user explicitly authorizes the agent to make those changes. This includes source files, tests, scripts, notebook code, and implementation-related configuration; do not apply changes indirectly through tools, generators, formatters, or other agents.
- By default, provide implementation instructions for the user to carry out themselves. Include the exact file paths, complete code for new files, exact replacement blocks or patches for existing files, any required dependency/configuration changes, and the commands and checks needed to implement and verify the result. Present these in the response without applying them.
- A request for help, a proposed feature, a bug report, or a general request to fix or implement something does not by itself authorize editing code. Permission must explicitly allow the agent to modify the relevant files; apply it only within the authorized scope.
- Reading files, reviewing code, and running checks that do not change code are allowed. Documentation edits may be made when requested, including updates to this guide.

## Purpose and project state

This repository supports the thesis **Training and Personalized Calibration for sEMG-Based Force Control in Virtual Reality**. The two central questions concern learning through repeated practice with real-time feedback, and improved force prediction through personal dynamometer-based calibration.

Selected materials from the previous Thesis archive are indexed in `docs/migration/README.md`. Research PDFs/university handouts and private transcripts are local-only and ignored. The repository supplies baseline filters, Track B synthetic processing/replay, validated calibration exports, frozen CNN features and a personal MLP. Versioned bundles and label-free prediction live in `src/semg_vr/models/`; see that README for `bundle_demo` and training commands. Real-device accuracy, VR integration and complete legacy reproduction remain pending; synthetic checks and draft protocols do not establish an approved study.

## Find context without scanning everything

1. Start with `git status --short --branch` to identify existing user changes.
2. Use the map below to choose the relevant directory. Read its README and only the files needed for the task. Do not reread the top-level README, full docs index, or every folder on each turn.
3. Search narrowly with `rg -n 'pattern' src/semg_vr/processing` or list a relevant subtree with `rg --files docs/study`. Broaden only when the targeted search is insufficient.
4. Check for a more specific `AGENTS.md` along the path being edited and follow it within its scope.
5. Treat this map as routing guidance, not proof that a file exists. Check the target and Git status if a referenced file is missing. Preserve user deletions; do not restore a file merely because an older README mentions it.

Avoid recursive full-workspace listings and bulk reads of papers, transcripts, data, checkpoints, results, or environments. The original Thesis archive contains remaining source documents; do not automatically ingest, move, or publish them. Migration does not authorize uploading ignored reference PDFs or transcripts.

## Folder map

| Location | Responsibility / first stop |
| --- | --- |
| `src/semg_vr/acquisition/` | Device adapters, connection lifecycle, timestamps, units, signal quality |
| `src/semg_vr/processing/` | Synchronization, filtering, windows, normalization, features |
| `src/semg_vr/calibration/` | Paired sEMG/reference-force collection and personal calibration |
| `src/semg_vr/models/` | Model loading, training, inference; distinct from stored weights |
| `src/semg_vr/realtime/` | Runtime messages, queues, transport, replay, stale/disconnect handling |
| `src/semg_vr/analysis/` | Offline metrics and analysis; initial metric implementation: `metrics.py` |
| `src/semg_vr/demo.py` | Initial synthetic demonstration entry point, when present |
| `apps/vr/` | VR application source; read its README before importing a project |
| `firmware/` | Custom device/bridge code only if actually required |
| `configs/` | Versioned settings; `demo.json` describes synthetic data, not study settings |
| `scripts/`, `notebooks/` | Small CLI utilities and numbered exploration; reusable logic belongs in `src/` |
| `tests/` | Automated behavior checks with synthetic fixtures |
| `experiments/` | Experiment records and a public registry for shareable/synthetic runs |
| `data/` | Ignored raw, interim, processed, external, and private working data |
| `models/` | Model cards/metadata; `checkpoints/` contains ignored weights |
| `results/` | Ignored generated artifacts in a new directory per run |
| `docs/` | Technical/research documentation; `assignment/` holds authored assignment files, `migration/` the import inventory, `local-reference/` ignored university PDFs |
| `literature/` | Canonical `references.bib`, `reading-matrix.csv`, `search-log.md`, and `notes/`; local PDFs ignored |
| `ideas/` | Proposals and optional extensions, with evidence and decision status |
| `lab-notebook/daily/`, `lab-notebook/meetings/` | Dated technical notes, agendas, decisions, actions |
| `writing/` | `main.tex`, `chapters/`, `appendices/`, curated `figures/` and `tables/`; build output ignored |
| `presentations/` | Editable `midterm/`, `poster/`, and `defence/` material |
| `assets/` | Shareable visual/design source; research outputs belong in `results/` first |
| `templates/` | Reusable paper, idea, experiment, meeting, lab-note, decision, and model-card templates, when present |
| `.github/`, `.vscode/` | CI/issue/PR templates and shared editor/debug/test configuration |

## Read by task

- **Implementation:** target module, `pyproject.toml`, and its callers/tests. Consult `docs/architecture.md` and `docs/baseline-handover.md` if present; otherwise check the relevant component README.
- **Hardware or calibration:** `docs/hardware/README.md`, `docs/protocols/calibration.md`, and the relevant adapter. Device model, SDK, sampling rate, and transport must be verified, not guessed.
- **Study or analysis:** `docs/study/design.md`, `docs/study/analysis-plan.md`, and `docs/study/session-checklist.md`. Keep proposals labeled draft and distinguish calibration accuracy from practice performance.
- **Literature:** `literature/README.md`, the bibliography, and relevant paper notes. Verify sources before adding claims or citations.
- **Writing:** `writing/README.md` and the relevant chapter. `main.tex` is a structural starter, not the official programme template.
- **Migrated documents:** `docs/migration/README.md`, `docs/assignment/README.md`, `docs/planning/imported-materials.md`, and `presentations/midterm/preparation.md`. Earlier discussion context is in `lab-notebook/meetings/2026-11-30-prior-discussions-summary.md`.
- **Planning or decisions:** `docs/planning/roadmap.md`, `docs/decisions/README.md`, and relevant experiment/meeting records.
- **Data or reproduction:** read `docs/data-management.md`, `docs/data-dictionary.md`, or `docs/reproducibility.md` if present. The essential constraints below apply even when those files are absent.
- **Setup or contribution:** `docs/setup.md` if present, `CONTRIBUTING.md`, and the actual `.github/workflows/ci.yml`.

## Commands and verification

The original demo and its tests were removed during cleanup; do not report old demo/CI checks as passing/current evidence. Current tests include filters, Track B processing/loaders, frozen features, training and bundles. Use `src/semg_vr/models/README.md` for the separate synthetic `bundle_demo`. Optional document generators use `docs/requirements.txt` and explicit new output paths; see `docs/planning/imported-materials.md` and `presentations/poster/README.md`.

Use Python 3.10 or newer; prefer the repository's existing `.venv`. Install only when needed with `python -m pip install -e .`. Dependencies/build settings belong in `pyproject.toml`.

From the repository root, with that environment active and the corresponding source/tests present:

```bash
python -m unittest discover -s tests -v
python -m semg_vr.models.frozen_cnn models/checkpoints/og_fine_tune.h5
```

The CNN command requires the local ignored model and the Python 3.10 / TensorFlow 2.12.0 baseline environment. It checks loading and synthetic feature extraction, not force prediction or sensor acquisition. The standard-library filter tests do not require TensorFlow. CI installs the training extra on Python 3.10 and 3.12 and checks the tests, installed demo help, and synthetic recording/preprocessing. Actual-CNN tests require local weights and run separately from public CI. The `semg-vr-demo` command now invokes `semg_vr.models.bundle_demo`, not the removed starter demo.

Run checks relevant to the change. Documentation-only edits normally need path/link review and `git diff --check`, not the full code suite. Missing tests or zero discovered tests are not evidence of passing behavior. Report what actually ran; distinguish automated verification from checks requiring hardware, VR, or LaTeX.

## Research and implementation rules

- Keep acquisition, preprocessing, calibration, model inference, VR transport, and offline analysis separate. Avoid hardware SDK imports at package import time.
- State units and clock domains explicitly. Never silently equate normalized force with Newtons, missing force with zero, or host arrival time with device capture time.
- Preserve raw inputs. Record configurations, seeds, revisions, hashes, quality flags, exclusions, and model/calibration IDs for reproducible runs.
- Split independent recordings/trials/sessions before overlapping windows. Fit preprocessing on training data only. Many windows from one participant are not independent participants.
- Separate observed findings, interpretations, proposals, and agreed decisions. Do not fabricate citations, measurements, study approvals, deadlines, or completed work.
- Use `YYYY-MM-DD-topic.md` for notes, `EXP-NNN` for experiments, `EXP-NNN-rNN` for runs, and stable citation keys. Link evidence rather than duplicating it across documents.

## Public repository and change boundaries

This is a public repository. Keep participant records/linkage, signed forms, recordings, credentials, licensed PDFs/SDK binaries, and model weights outside tracked files in appropriate storage. `.gitignore` is a convenience, not a security boundary or a backup. Clear sensitive notebook outputs and review figures before publishing. Preserve attribution and verify permission before importing third-party material.

Preserve unrelated user edits and deletions. Stage only the intended files; do not sweep an existing dirty working tree into a commit, reset it, or recreate removed scaffold content without a task-related reason. Follow the user's requested scope for commits/publishing and report any validation limitations.

## Keep this guide useful

When moving major folders, changing entry points/commands, importing the baseline, or settling the VR engine, update the affected rows and project-state note here in the same change. Keep this file concise: routing and durable rules belong here; detailed procedures, experiment results, and meeting history belong in their own files.
