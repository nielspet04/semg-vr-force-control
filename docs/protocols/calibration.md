# Personal calibration protocol — DRAFT

Purpose: compare the existing calibration procedure with user-specific calibration using synchronized dynamometer measurements. This is a design worksheet, not an approved human-participant procedure. Exact device operation and force/rest limits must be settled with supervisors and the device instructions.

## Decisions required

- Reference measurement units and live data interface; force/gesture actually measured.
- Electrode placement, wrist posture, mounting, and reproducibility checks.
- Baseline calibration definition and identical evaluation task for both procedures.
- Target levels, repetition count, durations, transition exclusion, rest, and stopping rules.
- Synchronization method, acceptable delay/drift, missing samples, and saturation checks.
- Model family, features/windows, normalization reference, train/evaluation split.

## Proposed stages

1. Confirm permission for the session, device readiness, placement, and protocol version.
2. Verify signal quality and the dynamometer reference measurement without treating a disconnected or missing signal as zero.
3. Collect paired sEMG/reference-force recordings with trial markers and recorded rest periods using the reviewed settings.
4. Align using preserved timestamps and a documented mapping. Inspect lag and loss; retain raw inputs.
5. Split independent calibration/evaluation recordings before window generation. Fit preprocessing and calibration only on training data.
6. Evaluate baseline and new calibration on the predefined held-out recording. Log units, error metrics, condition order, and quality flags.
7. Save the model/calibration artifact, manifest, and QC report in restricted run storage. Confirm valid output and recovery behavior before VR use.

## Record for each calibration

Protocol version; coded session reference (restricted); device/placement notes; configuration; input hashes; timestamp mapping; calibration/model ID; excluded intervals and reasons; held-out metrics; operator acceptance decision. Use [experiment template](../../templates/experiment.md).
