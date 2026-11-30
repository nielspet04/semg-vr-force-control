# Models

Baseline loading, training, and inference. Record input schema, preprocessing, force units, artifact hashes, and model limits.

## Frozen baseline CNN

`frozen_cnn.load_feature_extractor(path)` loads the existing HDF5 model with
the original pass-through `MyMagnWarping` and `MyScaling` compatibility layers,
selects `dense_8`, and freezes all weights. TensorFlow is imported on demand.
Input batches have shape `(N, 8, 100, 1)`; output features have shape `(N, 1024)`.
Call the returned model with `training=False` during feature extraction.
Filtering and channel ordering must match the baseline before calling it;
see [the preprocessing contract and fixture](../processing/README.md).

The original requirements pin TensorFlow 2.12.0. Use Python 3.10 for this
baseline; the synthetic demo and its tests were removed during cleanup.
To prepare a new environment from the repository root:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[baseline]"
.\.venv\Scripts\python.exe -m semg_vr.models.frozen_cnn models/checkpoints/og_fine_tune.h5
```

The first command requires Python 3.10 to be installed and registered with the
Python launcher. An existing compatible environment can also run the loader
by setting `$env:PYTHONPATH` to the repository's `src` directory.

The command checks loading, shapes, frozen weights, and finite/repeatable
features on synthetic inputs. It does not validate preprocessing or force
prediction accuracy. The complete legacy recording/training pipeline and the
new personal MLP remain to be integrated. See [the model card](../../../models/baseline-cnn.md).

The user-supplied `transformer.py` describes an architecture but is not used to
rebuild the saved model. Its configured seven classes differ from the saved
artifact's thirteen-class output. We use the saved graph and weights, ending
at `dense_8`, rather than the classification head.
