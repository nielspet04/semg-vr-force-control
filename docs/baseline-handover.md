# Baseline handover checklist

The original ML pipeline and VR prototype are not in this repository yet. Reproduce them before changing calibration or interaction behavior.

- [ ] Obtain the canonical source repositories/archive and identify the exact revision.
- [ ] Confirm permission to reuse/publish code, assets, datasets, pretrained weights, and SDKs. Record these in [the third-party register](third-party.md).
- [ ] Record Python, ML libraries, operating system, VR engine/editor, headset SDK, wristband, dynamometer, and firmware versions.
- [ ] Preserve the original environment specification and reproduction instructions.
- [ ] Import reusable Python into `src/semg_vr/`, and application source into `apps/vr/`; retain attribution and history where practical.
- [ ] Reproduce one existing calibration and one VR task; capture a run manifest and a lab note.
- [ ] Document force output units, gesture assumptions, channels, sampling/window rates, electrode placement, normalization, label alignment, and inference frequency.
- [ ] Measure disconnect behavior, latency, packet loss, and drift before attempting a user study.
- [ ] Separate calibration/training data from held-out evaluation recordings before generating windows.
- [ ] Record a comparison baseline and the minimal planned changes.

Keep vendor binaries, weights, and licensed data in approved storage with version/checksum references. Write a handover report in this folder when completed. Avoid importing entire old environments or generated Unity caches.
