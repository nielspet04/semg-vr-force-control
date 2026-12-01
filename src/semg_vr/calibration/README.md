# Calibration

Paired sEMG/reference-force collection and personal fitting. Follow the reviewed calibration protocol and keep evaluation recordings independent.

`dataset.py` validates participant/session identities, whole-block assignments,
preprocessing, source sample ranges and measured-force targets, with explicit
row exclusions. `track_b.py` adapts builder-v2 exports and original recordings;
the `check` split maps to reserved `final_check`. Real sessions require recorded
participant identity; synthetic sessions require an explicit caller identity.

The training CLI can save a unique personal bundle with `--bundle-root`.
See [model usage and exact PowerShell commands](../models/README.md).
The loader never filters or renormalizes incoming windows. Acquisition and
real-device calibration validation remain pending.
