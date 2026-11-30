# Third-party source and permissions register

This register records the source and permission status of the integrated baseline CNN code and local weights. The weights remain ignored; see [the model card](../models/baseline-cnn.md) for their checksum and the verified loading environment.

| Component / asset | Source URL | Revision / version | License / permission | Imported path | Notes |
| --- | --- | --- | --- | --- | --- |
| thesisForce CNN and compatibility layers | https://github.com/smartyklaver/thesisForce (based on https://github.com/MindRove/NaviFlame) | Local checkout HEAD `a60e3b62424ced158e58bf697f4e0d81d91e833a`; local file modifications not verified | No license file found in local checkout; reuse/redistribution permission not established | Local ignored `models/checkpoints/og_fine_tune.h5`; user-supplied `src/semg_vr/models/transformer.py`; adapted class definitions in `src/semg_vr/models/legacy_layers.py` | Source class definitions from `naviflame/utils.py`; see `models/baseline-cnn.md` for hash, attribution and limits. No publishing performed. |
| thesisForce EMG biquad filters | Same thesisForce / NaviFlame sources as above | Local `naviflame/utils.py`; fixture records the normalized source hash | Same unverified permission status as above | `src/semg_vr/processing/baseline_biquad.py` | `FilterTypes` and `BiquadMultiChan` class bodies copied unchanged; factory settings from `examples/example.py`. Synthetic conformance fixture only, no participant data. |

Fill the register before importing external material. Preserve notices and attribution. Distinguish source code permission from permissions for weights, datasets, questionnaires, images, and VR assets. Do not assume access or citation gives redistribution permission. Choose the project's own license jointly before adding a LICENSE file.
