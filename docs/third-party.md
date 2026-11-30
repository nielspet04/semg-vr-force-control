# Third-party source and permissions register

No baseline implementation, SDK, paper PDF, dataset, or pretrained model is included in the initial scaffold. The Python demo uses the standard library. The build backend is setuptools. CI uses GitHub's checkout/setup-python actions pinned to reviewed revisions in the workflow.

| Component / asset | Source URL | Revision / version | License / permission | Imported path | Notes |
| --- | --- | --- | --- | --- | --- |
| thesisForce CNN and compatibility layers | https://github.com/smartyklaver/thesisForce (based on https://github.com/MindRove/NaviFlame) | Local checkout HEAD `a60e3b62424ced158e58bf697f4e0d81d91e833a`; local file modifications not verified | No license file found in local checkout; reuse/redistribution permission not established | Local ignored `models/checkpoints/og_fine_tune.h5`; user-supplied `src/semg_vr/models/transformer.py`; adapted class definitions in `src/semg_vr/models/legacy_layers.py` | Source class definitions from `naviflame/utils.py`; see `models/baseline-cnn.md` for hash, attribution and limits. No publishing performed. |

Fill the register before importing external material. Preserve notices and attribution. Distinguish source code permission from permissions for weights, datasets, questionnaires, images, and VR assets. Do not assume access or citation gives redistribution permission. Choose the project's own license jointly before adding a LICENSE file.
