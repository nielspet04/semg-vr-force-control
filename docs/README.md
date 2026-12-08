# Documentation index

| Need | Start here |
| --- | --- |
| Understand the migration and local-only files | [Migration inventory](migration/README.md) |
| Find the assignment and editable earlier layout | [Assignment documents](assignment/README.md) |
| Understand the intended technical direction | [Hand-dynamometer pipeline plan](planning/hand-dynamometer-pipeline-plan.md) |
| Locate acquisition and recording code | [Force sources](../src/semg_vr/acquisition/force_sources.py), [queue worker](../src/semg_vr/acquisition/force_worker.py), [raw recorder](../src/semg_vr/acquisition/force_recorder.py) |
| Find synthetic processing, replay, and calibration exports | [Synthetic sessions](../src/semg_vr/acquisition/dummy_session.py), [processing](../src/semg_vr/processing/README.md), [replay](../src/semg_vr/realtime/replay.py), [calibration](../src/semg_vr/calibration/README.md) |
| Load the baseline CNN and check its provenance | [Model loading](../src/semg_vr/models/README.md), [model card](../models/baseline-cnn.md), [source register](third-party.md) |
| Consult historical timeline/source | [Imported planning material](planning/imported-materials.md) |
| Choose the next task | [Roadmap](planning/roadmap.md) |
| Find equipment and integration checks | [Hardware](hardware/README.md) |
| Prepare calibration | [Calibration draft](protocols/calibration.md) |
| Plan a study | [Study design](study/design.md), [session checklist](study/session-checklist.md) |
| Define analysis before outcomes | [Analysis plan](study/analysis-plan.md) |
| Track ethics preparation | [Ethics](ethics/README.md) |
| Record a technical choice | [Decisions](decisions/README.md) |
| Find experiment records and run conventions | [Experiments](../experiments/README.md) |
| Find earlier thesis discussion | [Prior discussions summary](../lab-notebook/meetings/2026-11-30-prior-discussions-summary.md) |
| Find university instructions | [Local reference material](local-reference/README.md) |
| Prepare a presentation | [Midterm checklist](../presentations/midterm/preparation.md), [poster source and generation](../presentations/poster/README.md) |
| Find literature and writing | [Literature](../literature/README.md), [writing](../writing/README.md) |

Drafts and historical concepts do not establish an implemented system or an approved protocol. Local PDFs/transcripts are ignored and do not accompany a Git clone. Do not recreate removed starter documentation merely to satisfy old links; add focused documentation when the actual implementation needs it.

## Implementation and verification

- Read the changed module, its callers, and corresponding [tests](../tests/). Keep acquisition, preprocessing, calibration, inference, VR transport, and analysis separate. Load hardware SDKs only when needed so offline tools remain usable.
- Prefer the repository's `.venv` and Python 3.10 or newer. [Package metadata](../pyproject.toml) defines dependencies, extras, and installed commands. The [CI workflow](../.github/workflows/ci.yml) lists the current checks, including `python -m unittest discover -s tests -v` and synthetic recording and preprocessing smoke tests.
- `semg-vr-demo` runs the [synthetic bundle demonstration](../src/semg_vr/models/README.md#runnable-synthetic-demonstration). The [frozen CNN check](../src/semg_vr/models/README.md#frozen-baseline-cnn) needs local weights and the Python 3.10 / TensorFlow 2.12.0 baseline environment. It verifies loading and synthetic feature extraction. Hardware and VR checks require separate evidence.

## Research records

- Verify the device model, SDK, sampling rate, and transport before using real hardware. Keep normalized force distinct from Newtons, preserve missing readings, and distinguish host arrival time from device capture time.
- Record revisions, configurations, seeds, input hashes, quality flags, exclusions, and model/calibration IDs. Keep generated outputs in a new ignored `results/` directory per run. Use [contribution conventions](../CONTRIBUTING.md#research-conventions) for filenames and citation keys.
- Verify sources for claims and citations. Separate observations, interpretations, proposals, and agreed decisions. Keep windows from the same participant grouped when assessing generalization across participants.
