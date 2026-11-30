# Hand dynamometer pipeline and supervised MLP calibration

## 1. Objective and agreed approach

Build a new repository from the previous thesis baseline, prepare the complete workflow using dummy data, and replace the dummy force source with the **Vernier Go Direct Hand Dynamometer GDX-HD** when it arrives.

The first version will support:

- **Grip calibration**, with consistent hand position and armband placement.
- **Bluetooth as the primary connection**, with USB for troubleshooting.
- Live force measurements as supervised training labels.
- Additional labelled recording blocks and retraining between blocks during development.
- **One fixed model, scaler and personal force reference throughout each participant's main practice session.**
- Pinch calibration as a later extension.

The device supports Bluetooth and USB, measures force over an operational range of **0–600 N**, and has a maximum sampling rate of **10 Hz** with **0.1 N resolution**. Resolution should not be interpreted as measurement accuracy. [Vernier manual](https://www.vernier.com/manuals/gdx-hd/)

The central data flow will be:

```mermaid
flowchart LR
    E[MindRove EMG] --> W[Filter and create EMG windows]
    W --> C[Frozen CNN feature extractor]
    C --> X[EMG features]
    D[Dummy source or dynamometer] --> A[Align measured force with each window]
    W --> A
    X --> T[Train user-specific MLP]
    A -->|Force labels| T
    T --> M[Validated model bundle]
    X --> P[Predict force]
    M --> P
    P --> U[Unity feedback and tasks]
```

**The dynamometer supplies the answer during calibration. The model learns to estimate that answer from EMG.** Normal inference therefore remains possible without the dynamometer.

## 2. Implementation before the dynamometer arrives

### A. Establish the new repository and reproduce the baseline

Start from a recorded commit of [thesisForce](https://github.com/smartyklaver/thesisForce), preserve its history and attribution, and retain the original repository as an upstream remote.

Before changing its behaviour:

- Reproduce model loading, recording, training and inference.
- Locate the pretrained CNN and verify its required custom layers.
- Record the working Python and dependency versions; start with Python 3.10 for compatibility with the documented baseline.
- Save a small baseline recording and its training report.
- Keep a `legacy` configuration that reproduces the previous workflow.

The existing training code extracts CNN features from `dense_8`, standardizes them, and trains an `MLPRegressor` with hidden layers `(32, 16)`, `tanh`, `lbfgs`, `alpha=0.01`, and `random_state=42`. Retain those settings initially so changes in labels and data handling can be assessed separately from architecture changes. [Baseline training implementation](https://github.com/smartyklaver/thesisForce/blob/main/naviflame/fine_tune.py)

The baseline CNN asset is an explicit dependency: acquisition and dummy-data work can proceed without it, but model integration is complete only after the real asset loads successfully.

### B. Introduce interchangeable force sources

Create a shared `ForceSource` interface with:

```text
connect → start → read samples → stop → disconnect
```

Implement four sources:

| Source | Purpose |
|---|---|
| `dummy` | Generate force measurements in real time before hardware is available |
| `replay` | Read previously saved measurements at original timing or faster |
| `vernier_ble` | Primary live dynamometer connection |
| `vernier_usb` | Diagnostic connection using the same downstream pipeline |

Use Vernier's **`godirect` library directly** inside the hardware adapters. It supports USB and BLE; the simpler `gdx` wrapper belongs to Vernier's examples rather than being installed automatically with `godirect`. [Vernier Python library](https://github.com/VernierST/godirect-py), [Python integration guide](https://vernierst.github.io/godirect-examples/python/)

Keep acquisition independent of plotting, CNN inference and Unity communication. A slow consumer must not delay reading the sensor. Recording overflow must stop or invalidate the affected block visibly; it must not silently discard training data.

### C. Define what a sample and session contain

Use **newtons internally** and normalized force for model targets and VR percentages.

| Record | Required contents |
|---|---|
| Force sample | Sample time, receive time, local sequence number, raw force in N, source and validity |
| EMG recording | Eight raw channels, sample times, receive times and discontinuity markers |
| Session metadata | Participant pseudonym, session ID, device IDs, configuration, zero offset and personal reference |
| Protocol event | Block ID, phase, instructed target, start/end and training/validation/check assignment |
| Derived training example | EMG window, measured-force label, time interval, block ID and quality flags |

Store raw EMG in chunked NumPy files, force and events in CSV, and metadata in JSON. Derived windows and CNN features must be reproducible from those raw recordings.

Keep synthetic sessions explicitly marked. Selecting a real source must never silently fall back to dummy data.

### D. Build useful dummy data

Provide deterministic scenarios with a fixed random seed:

- Rest and constant-force holds.
- Slow ramps up and down.
- Repeated contractions and release.
- Small noise and baseline drift.
- Delayed delivery, missing samples, invalid values and disconnection.

Generate force at **10 Hz**, matching the device limit. Provide synthetic eight-channel EMG at **500 Hz** so the whole recording and alignment workflow can run without either device.

Use two distinct checks:

1. **Full pipeline check:** synthetic EMG and force test timing, shapes, recording, replay, training execution and Unity feedback.
2. **MLP learning check:** controlled synthetic feature vectors with a known force relationship verify that the regressor can learn and generalize.

Arbitrary dummy force paired with real EMG is suitable for checking data flow, but cannot establish useful force-prediction accuracy. Likewise, synthetic raw EMG passing through the pretrained CNN does not guarantee a learnable force representation.

**Deliverable:** one reproducible demonstration that records dummy input, reloads it, constructs labelled examples, trains a model and streams predictions.

### E. Align the two streams correctly

The baseline uses eight EMG channels and **100-sample windows**, corresponding to 200 ms at 500 Hz. Its input tensor is shaped as `(8, 100, 1)` per window. Preserve that CNN input format. [Baseline recording implementation](https://github.com/smartyklaver/thesisForce/blob/main/naviflame/record.py)

For the new workflow:

- Filter each incoming EMG sample once, then maintain a rolling buffer.
- Create a 200 ms window every **100 ms**.
- Assign its label as the **time-weighted mean measured force over the same 200 ms interval**.
- Interpolate force only between valid neighbouring measurements.
- Reject windows crossing a recording discontinuity or a force gap greater than 200 ms.
- Do not extrapolate missing force labels or substitute zero.

Use one session monotonic clock for software alignment. Preserve SDK timestamps and receive timestamps separately. Where acquisition timestamps are unavailable, mark estimated sample times explicitly; reconstructed timestamps must not be presented as hardware synchronization.

The initial alignment uses no fitted physiological delay. Slow ramps and holds reduce sensitivity to residual timing error. Investigate any EMG–force lag using development recordings only, and record any later alignment change in the configuration.

**Example:** an EMG window covering 12.0–12.2 seconds receives the average measured force over that interval, regardless of the target the participant was instructed to reach.

## 3. MLP training and additional live data

### Replace fixed labels with measured labels

The baseline assigns one force-level ID to every window within a recording. Replace that with one continuous measured-force label per aligned window.

Define the personal force scale before collecting the training blocks:

$$
y_i=\frac{\max(0,\overline{F_i}-F_{\text{zero}})}{F_{\text{reference}}}
$$

Here, `F_reference` is already corrected for the zero offset.

For example, a measured force of 80 N with a personal reference of 200 N produces a target of **0.40**.

Save this reference in the session and model bundle. Do not renormalize whenever another block is added, or normalize by the maximum label in the latest training batch.

Retain original measurements and values above 100% in the data. Clip only the displayed gameplay value when the UI requires a 0–100% range.

### Make training and inference explicit interfaces

Introduce these logical operations:

| Operation | Input → output |
|---|---|
| `build_dataset` | Raw session and events → aligned windows, labels and block assignments |
| `extract_features` | EMG windows → frozen CNN feature vectors |
| `train_candidate` | Training examples and separate validation blocks → candidate bundle and metrics |
| `predict` | New EMG window and model bundle → force estimate, timestamp and validity |

A model bundle must contain the MLP, feature scaler, force reference, zero offset, CNN identity/checksum, preprocessing configuration, training block IDs and validation results.

Fit the feature scaler **only on training features**. Apply that same scaler during validation and inference.

### Feed extra live data through additional labelled blocks

Use this update procedure during development:

1. Record a new block while both the armband and dynamometer are active.
2. Align the streams and reject invalid windows.
3. Add valid examples to that participant's existing training pool.
4. Refit a fresh scaler and MLP using the combined training pool.
5. Evaluate the candidate against the same reserved validation blocks.
6. Activate the complete candidate bundle between blocks if it passes.
7. Retain the previous bundle for rollback.

Retraining on the combined pool avoids letting the latest contraction replace the earlier force range.

The first version will use `.fit()` with the baseline `lbfgs` model. Continuous updates through `partial_fit()` would require a different optimizer and a separate adaptation design; they are outside this version. [scikit-learn MLP documentation](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPRegressor.html)

Additional blocks must belong to the same participant and compatible armband placement. Repositioning the armband starts a new calibration session.

### Prevent misleading validation results

Assign entire contractions or recording blocks to a split **before creating overlapping windows**. Neighbouring windows from the same contraction must stay together.

For the initial protocol:

- First ramp and target holds: training.
- Second ramp: validation.
- Later 40% and 60% contractions: independent final check.

Never train on the final-check contractions. If calibration is revised after a failed check, collect fresh check contractions.

Report MAE and RMSE in N and percentage points of the personal reference, plus bias and errors across force ranges. Include R² when the evaluated block has sufficient force variation; do not make it the sole acceptance criterion.

## 4. Bluetooth integration, calibration and Unity

### Hardware arrival procedure

The first successful live demonstration must use **Bluetooth**.

1. Charge the device and confirm that it works in Vernier Graphical Analysis.
2. Close Graphical Analysis before connecting the Python collector.
3. Discover and select the device by its recorded identity.
4. Enable **force channel 1** and request a **100 ms sampling period**.
5. Record unloaded readings, controlled squeezes and releases.
6. Verify units, observed sample rate, batching, timing and disconnection behaviour.
7. Run the same dataset builder used for dummy recordings.

Vernier documents force as channel 1. Its Python guide supports explicit BLE device selection and a 100 ms collection period. [Channel mapping](https://www.vernier.com/til/16315), [Collection guide](https://vernierst.github.io/godirect-examples/python/)

Let the library manage the BLE connection rather than requiring manual Windows pairing. USB remains available to isolate a Bluetooth-specific failure.

### Initial grip calibration protocol

Build on the calibration procedure already drafted in the thesis workspace:

| Phase | Initial procedure | Purpose |
|---|---|---|
| Setup | Record hand, grip, posture and armband placement; warm up EMG filters | Consistent conditions |
| Zero | Five seconds unloaded in the intended orientation | Establish `F_zero` |
| Personal reference | Two comfortable maximum squeezes of 3 s, with 45 s rest | Establish personal range |
| Training ramp | One 10 s ramp: 0 → 80% → 0, followed by rest | Cover continuous force levels |
| Training holds | 30%, 50% and 70%, each for 3 s, randomized; 10 s rest between holds | Improve coverage |
| Validation ramp | A separate 10 s ramp after rest | Evaluate a separate contraction |
| Training | Participant rests while the candidate is fitted | Produce model bundle |
| Independent check | Two repetitions each at 40% and 60%, with release and rest | Check prediction on unseen contractions |

Set the personal reference to the highest valid **500 ms mean** from the reference squeezes, reducing sensitivity to a single spike. Keep the reference recordings separate from model fitting.

Targets guide the participant; **actual measured force remains the label**, even when the target is missed.

The initial validated task range is **0–80% of the personal reference**. Treat higher forces and different grips as unvalidated until separately tested.

### Unity behaviour

Retain compatibility with the existing float prediction stream on UDP port 5005. Add a separate versioned telemetry stream on port 5006 carrying:

- Calibration phase and instructed target.
- Measured force and predicted force as separate fields.
- Sample validity, sequence number and model ID.
- Consistent normalized units.

During calibration, Unity shows the target and measured force. After training, the check view also shows the prediction; task responses use the prediction.

Generate one prediction per new EMG window instead of waiting for the baseline's multi-window batch. This gives a nominal **10 Hz update rate**; measure actual processing and display latency. The baseline currently averages predictions before transmitting them. [Baseline inference implementation](https://github.com/smartyklaver/thesisForce/blob/main/naviflame/inference.py)

If force data becomes stale for more than 500 ms, mark the measurement unavailable, pause the calibration block and prevent invalid labels from entering training. A valid zero-force reading must remain distinguishable from missing data. After reconnection, repeat the interrupted block.

For the main practice session, load and lock the approved bundle. Record its ID with every task block. Any necessary recalibration ends that experimental run and starts a separately identified run.

## 5. Verification, delivery order and completion criteria

### Required verification

| Area | Acceptance check |
|---|---|
| Dummy recording | A 10-minute run saves complete, readable recordings with explicit source identification |
| Replay | Replaying a session reconstructs the same windows and labels within numerical tolerance |
| Alignment | Known synthetic timestamps produce the expected labels; gaps invalidate affected windows |
| Regression | The controlled feature fixture learns its known relationship on separate blocks |
| Split integrity | No contraction or overlapping window appears in both training and validation/check data |
| Model persistence | Reloading a bundle reproduces predictions; incompatible preprocessing is rejected |
| Additional data | A new block produces a candidate without overwriting the active bundle |
| Bluetooth | A 10-minute live run achieves at least 99% of expected samples, with interruptions reported |
| Responsiveness | Target p95 processing delay below 200 ms from EMG window end to Unity receipt; sensor and window delays reported separately |
| Fault handling | Disconnects, stale data and recording failures pause calibration without creating false labels |
| Study freeze | Model, scaler and reference remain unchanged throughout the practice session |

Use initial **engineering gates** of:

- Independent-check MAE ≤10 percentage points of the personal reference.
- Mean prediction during unloaded release within 5 percentage points of zero.
- Complete valid recordings for the check contractions.

These are provisional pilot thresholds, not established device or model performance. Fix the final thresholds before participant data collection.

For development updates, require validation MAE to improve or remain equal, with no force-range MAE worsening by more than 2 percentage points.

### Delivery sequence

| Milestone | Work | Reviewable result |
|---|---|---|
| 1 — Baseline | New repository, working environment, CNN loading and legacy reproduction | Documented baseline run |
| 2 — Dummy acquisition | Shared interfaces, generator, recorder, replay and diagnostic plot | Hardware-free recording demonstration |
| 3 — Supervised dataset | Timestamp alignment, measured labels, split rules and model bundles | Reproducible training report |
| 4 — Additional data | Combined-pool retraining, validation and bundle activation | Demonstration of a successful and rejected update |
| 5 — Unity preparation | Calibration display, telemetry and stale-data handling | Complete dummy calibration in VR |
| 6 — Hardware arrival | BLE adapter qualification and real recordings | First live force trace and usable dataset |
| 7 — Pilot | Complete real calibration, independent check and fault tests | Versioned protocol and configuration ready for the study |

Milestones 1–5 can be completed before the dynamometer arrives. Prepare the BLE adapter during that period, but mark it unverified until tested on the actual device.

For the supporting calibration comparison, train two models on identical recordings and splits: one using instructed targets as labels, and one using measured force. Keep architecture, preprocessing and personal reference identical, then evaluate both against measured force on separate check contractions.

**Completion means:** switching from dummy to Bluetooth requires a source/configuration change; the same recording, alignment, training and Unity workflow continues to work; additional labelled blocks can produce a validated replacement model; and the main study can run with a fixed, traceable calibration.

Assumptions are one participant-specific model, one consistent grip and armband placement, and a Windows collection computer. Pinch, continuous online adaptation and transfer to other hand actions remain later work. Physical force accuracy in another grip or posture requires its own dynamometer validation.
