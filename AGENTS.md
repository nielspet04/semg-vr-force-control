# Agent guide

## Permission and workspace

- Get explicit permission before creating, editing, moving, or deleting code, tests, scripts, notebook code, or implementation configuration, including through generators, formatters, or other agents. A general request to fix or implement something does not authorize code edits. Reading, reviewing, and running checks that leave code unchanged are allowed. Edit documentation when requested.
- Without explicit code-edit permission, give the user exact paths, full new-file contents, replacement blocks or patches, dependency and configuration changes, and commands to implement and verify the change.
- Start with `git status --short --branch`. Preserve unrelated edits and deletions. Check for nested `AGENTS.md` before editing. Stage only intended files and follow the user's scope for commits and publishing.
- This repository is public. Keep participant records and linkage, signed forms, recordings, transcripts, credentials, licensed PDFs and SDK binaries, and model weights out of Git. Clear sensitive notebook outputs and review figures before publishing. Verify attribution and permission before importing third-party material. Leave the original Thesis archive and ignored references in place unless the task calls for using them.

## Find the right context

Pick the closest entry below, then read the target file and its immediate callers or tests. Use `rg -n` or `rg --files` in the relevant subtree. Broaden only when needed. Avoid bulk reads of local papers, transcripts, data, checkpoints, results, or environments. Check that referenced paths exist and preserve intentional deletions.

| Task | Start here |
| --- | --- |
| Acquisition, devices, clocks | [Acquisition source](src/semg_vr/acquisition/) and [hardware](docs/hardware/README.md) |
| Filters, alignment, windows | [Processing](src/semg_vr/processing/README.md) |
| Calibration, training, prediction | [Calibration](src/semg_vr/calibration/README.md) or [model commands and APIs](src/semg_vr/models/README.md) |
| Replay or VR | [Replay source](src/semg_vr/realtime/replay.py) or [VR integration](apps/vr/README.md) |
| Study or analysis | [Study design](docs/study/design.md) or [analysis plan](docs/study/analysis-plan.md) |
| Literature or thesis writing | [Literature](literature/README.md) or [writing](writing/README.md) |
| Setup, verification, planning, archives, presentations | [Documentation index](docs/README.md) |

## Research and verification

State units and clock domains explicitly. Preserve raw inputs, split independent recordings before making overlapping windows, and fit preprocessing on training data only. Keep calibration accuracy separate from practice performance. Label draft protocols and distinguish synthetic checks from real-device, VR, and study evidence.

Run checks that match the change. For documentation, check links and run `git diff --check`. Report what ran and what still needs verification. Keep this guide short and update routes when entry points move.
