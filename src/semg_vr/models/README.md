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
baseline. The model-bundle demo below is separate from the removed original demo.
To prepare a new environment from the repository root:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[baseline,training]"
.\.venv\Scripts\python.exe -m semg_vr.models.frozen_cnn models/checkpoints/og_fine_tune.h5
```

The first command requires Python 3.10 to be installed and registered with the
Python launcher. An existing compatible environment can also run the loader
by setting `$env:PYTHONPATH` to the repository's `src` directory.

After installation, `semg-vr-demo` invokes `semg_vr.models.bundle_demo` with the
same arguments shown below. This replaces the removed starter demo entry point.
Public CI uses Python 3.10/3.12 with the training extra, tests the installed
command's help and synthetic recording/preprocessing, and skips actual-CNN
checks because the private local weights are unavailable there.

The command checks loading, shapes, frozen weights, and finite/repeatable
features on synthetic inputs. It does not validate preprocessing or force
prediction accuracy. A personal MLP, persistence and prediction are now supplied
below; complete legacy reproduction is not claimed.
See [the model card](../../../models/baseline-cnn.md).

The user-supplied `transformer.py` describes an architecture but is not used to
rebuild the saved model. Its configured seven classes differ from the saved
artifact's thirteen-class output. We use the saved graph and weights, ending
at `dense_8`, rather than the classification head.

## Personal model bundles

`training.train_candidate()` fits `StandardScaler` on training blocks and a
participant-specific `MLPRegressor` on their scaled features. Validation blocks
only supply validation metrics. Final-check blocks remain reserved: they never
enter scaler fitting/transformation, MLP fitting/prediction or validation scoring
inside training. Their frozen CNN features may already have been extracted.

`bundle.create_bundle(candidate)` snapshots the fitted estimators and metadata;
`save_bundle(bundle, root)` creates `root/<bundle UUID>/`. Each candidate snapshot
gets a new UUID. Saving the same ID again raises `FileExistsError`. Schema v1
contains the participant/session, fixed force calibration, CNN checksum,
`dense_8`, dimensions, full preprocessing configuration and canonical SHA-256 ID,
whole-block assignments and boundaries, accepted row identities/sample ranges,
source hashes/provenance, exclusions, validation metrics, dependency versions,
estimator parameters, iterations and convergence warnings. Track B's original
report, including upstream rejections, remains in provenance. The bundle adds no
raw windows or force labels; provenance is retained as supplied. Identity and row
metadata remain private.

Each directory contains `manifest.json`, `estimators.pkl` and `COMPLETE`.
Payloads are flushed before the completion marker is atomically published.
Failed/interrupted writes remain in an unusable directory, usually with
`INCOMPLETE`; a missing `COMPLETE` is always rejected. Keep that directory for
inspection and create a fresh bundle for a retry. The loader verifies completion,
hashes, schema, metadata and fitted estimator consistency. This protocol detects
incomplete/corrupt writes; it does not promise power-loss durability on every
filesystem. Hashes establish consistency, not authenticity. **Load only trusted
local bundles: Python pickle can execute code.**

The compatibility policy requires the same Python major/minor and exact recorded
NumPy, SciPy, scikit-learn, threadpoolctl and TensorFlow versions. Python patch
differences are allowed. A feature-only environment without TensorFlow can create
and reload a feature-only bundle there; absence is recorded and must match.
There is no permissive compatibility flag or automatic estimator migration.
Recreate the environment or retrain in the target environment.

Use ignored/private storage. The default `results/model-bundles` and all demo
outputs below are ignored by this repository. Do not copy model metadata,
estimators, participant records or CNN weights into tracked source directories.
No additional dependencies beyond the existing `[baseline,training]` extras
are needed.

## Runnable synthetic demonstration

From the repository root in PowerShell, with the local ignored CNN available:

```powershell
Set-Location 'C:\Users\Emiel\Documents\MasterThesis\semg-vr-force-control'
$demoRun = Join-Path 'results' ('model-bundle-demo-' + [guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m semg_vr.models.bundle_demo --output $demoRun --cnn models/checkpoints/og_fine_tune.h5 --preprocessing tests/fixtures/baseline_preprocessing/metadata.json
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
git diff --check
```

The demo creates two distinct synthetic ramp recordings with seeds 42 and 43,
uses existing Track B processing, trains on the first recording's assigned
training blocks, saves/reloads, and predicts eight windows from the second
recording without passing labels. `demo-report.json` prints the bundle path,
predictions, validation metrics and reload difference. The output directory must
be new; a failed run is retained. The demo is an integration check and its force
metrics are **not real EMG accuracy**.

To save a model from an existing Track B export, substitute your actual paths
and recorded identities (synthetic identities must be explicitly supplied):

```powershell
.\.venv\Scripts\python.exe -m semg_vr.calibration.track_b --session data/raw/my-session --export data/processed/my-export --preprocessing tests/fixtures/baseline_preprocessing/metadata.json --participant P001 --session-id my-session --cnn models/checkpoints/og_fine_tune.h5 --bundle-root results/model-bundles
```

## Label-free prediction API

```python
import json
import numpy as np
from semg_vr.models.bundle import load_bundle
from semg_vr.models.prediction import ForcePredictor

# Use the actual path printed by training/demo, and the intended participant.
bundle = load_bundle("results/model-bundles/<bundle-UUID>")
predictor = ForcePredictor(
    bundle, "models/checkpoints/og_fine_tune.h5",
    expected_participant_id="P001",
)
approved = json.loads(open(
    "tests/fixtures/baseline_preprocessing/metadata.json", encoding="utf-8"
).read())["config"]
# A caller-supplied array of NEW, already processed windows; no force labels.
windows = np.load("data/processed/new-windows.npy", allow_pickle=False)
prediction = predictor.predict(windows, preprocessing_config=approved, batch_size=32)
print(prediction.normalized_force)
print(prediction.zero_corrected_force_N)
```

`ForcePredictor` verifies the actual CNN file hash before/after loading and each
prediction call, the frozen state, actual feature layer and dimensions.
Windows must be finite float32 arrays with nonempty shape `(N,8,100,1)`.
The supplied preprocessing configuration must hash to the saved ID. Features
are extracted with `training=False`; the saved scaler and MLP are only applied,
never fitted. Invalid/nonfinite features or predictions abort the call. Upstream
processing, channel quality and warm-up enforcement remain Track B's job; a
matching declared configuration cannot prove how samples were processed.

The force convention is fixed for the participant:

```text
training target = max(0, measured_window_mean_N - zero_offset_N) / reference_N
prediction.zero_corrected_force_N = prediction.normalized_force * reference_N
```

`reference_N` is already zero-corrected and is never replaced by a dataset
maximum. Predictions above 1.0, and negative raw MLP outputs, remain unclipped.
The returned Newton values exclude the sensor zero offset. For example, with
reference 200 N and offset 5 N, prediction 1.2 means 240 N zero-corrected force;
an original-sensor-scale estimate would be 245 N and is not returned by this API.

## Retained settings, intentional changes and verification

The frozen saved CNN, pass-through compatibility layers, `dense_8` features,
baseline filter order/channel order and 100-sample windows are retained.
The personal MLP retains `(32,16)`, `tanh`, `lbfgs`, `alpha=0.01`,
`max_iter=5000`, `random_state=42`; no classifier-head reconstruction is used.
Measured-force calibration uses aligned measured means, a fixed personal
zero-corrected reference and explicit offset, training-only scaling, existing
whole-block splits, exclusion reporting and an untouched final check. These
choices do not reproduce the entire original legacy workflow or its evaluation.

Tests cover deterministic known-feature relationships, scaler leakage and
final-check isolation, metadata/schema/dependency rejection, estimator state,
input/CNN/preprocessing rejection, failed writes, corruption, previous-bundle
preservation, exclusion provenance and save/reload prediction equivalence.
Feature-only reload tolerance is `rtol=1e-12, atol=1e-12`; the actual-CNN
reload/demo tolerance is `rtol=1e-10, atol=1e-12` with the same batch partition.
The separate extraction test permits float32 batch-size variation of
`rtol=1e-5, atol=1e-6` at the feature layer. Cross-platform or different-batch
force prediction equivalence is not established by these checks. Actual-CNN
tests explicitly skip when local weights or TensorFlow are missing.

Real-device accuracy, independent real-session evaluation, physical EMG units
and electrode mapping, VR integration and original pretraining provenance
remain unverified. No device or processing algorithms are changed here.
