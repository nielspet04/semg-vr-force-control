# Baseline CNN — og_fine_tune.h5

- Status: local pretrained artifact; loading/inference integration only.
- Source: local `MasterThesisMarie/thesisForce/naviflame/models/og_fine_tune.h5`,
  corresponding repository https://github.com/smartyklaver/thesisForce.
- Source checkout HEAD: `a60e3b62424ced158e58bf697f4e0d81d91e833a`.
  Local checkout cleanliness could not be verified by Git; this revision is
  a provenance reference, not proof that every local file matches it.
- Local artifact: `models/checkpoints/og_fine_tune.h5` (ignored by Git).
- Size: 65,136,600 bytes.
- SHA-256: `dc552b5c4de27807cb05143a7140b7184a45aa96f4d1012cdca072ef86a6726a`.
- Saved artifact metadata: Keras 2.10.0, TensorFlow backend.
- Original project requirements: TensorFlow 2.12.0.
- Citation: M. Berx, M. Klaver, J. Sameri, M. Torres Vega, *Enhancing Virtual
  Reality Experiences Using EMG-Based Force Prediction*, KU Leuven, 2026.
  Based on MindRove/NaviFlame.
- License/permission: not established from the local checkout. Local integration
  does not establish redistribution permission; no weights are committed.

## Inputs and outputs

Input: preprocessed EMG batches `(N, 8, 100, 1)`. The plan interprets 100 samples
as 200 ms at 500 Hz. Baseline code review and the installed SDK descriptor
confirm EMG rows `[0,1,2,3,4,5,6,7]` without reordering. The original filters
and numerical fixture are documented in
[the preprocessing guide](../src/semg_vr/processing/README.md). Physical input
units, electrode mapping and real acquisition remain unverified.

The original classifier has thirteen outputs. Force calibration uses only the
1,024-dimensional output of `dense_8`; these features have no force units.
All feature-extractor weights are frozen. A participant-specific scaler and
MLP must be fitted separately before any force predictions can be produced.

The original inference compatibility classes `MyMagnWarping` and `MyScaling`
both return their input unchanged. The loader preserves that behavior and
loads with `compile=False`.

## Validation and limits

Verified locally on 2026-11-30 with the previous project's existing Python
3.10.11 / TensorFlow 2.12.0 / Keras 2.12.0 / NumPy 1.23.5 / h5py 3.16.0
environment. The actual artifact loaded successfully, two synthetic windows
produced shape `(2, 1024)`, repeated inference matched, all features were finite,
and the extractor had zero trainable weights. Its SHA-256 also matched the
original project's model file. No packages were installed or changed in the
previous project's environment.

The executable smoke check in `semg_vr.models.frozen_cnn` tests actual loading,
input/output shapes, frozen weights, and finite/repeatable features using
synthetic inputs. It does not establish useful force prediction, reproduce
the full baseline, or validate physical units, grip, posture or electrode
placement. Original pretraining dataset and evaluation provenance remain
unverified.
