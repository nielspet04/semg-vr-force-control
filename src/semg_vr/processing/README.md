# Processing

Clock alignment, filtering, windowing, normalization, and feature extraction. Fit transformations on training data only and preserve raw inputs.

## Baseline filter handoff

[`baseline_biquad.py`](baseline_biquad.py) contains the original thesisForce
`FilterTypes` and `BiquadMultiChan` class bodies, unchanged. It depends only on
the Python standard library. `make_baseline_filters()` returns fresh filters:

1. High-pass 4.5 Hz, Q=0.5.
2. Notch 50 Hz, Q=4.0.
3. Low-pass 100 Hz, Q=0.5.

Sampling is 500 Hz, with eight SDK rows in order `[0,1,2,3,4,5,6,7]`.
The original class accepts frequency divided by the sampling rate; all stages
use `peakGainDB=0.0`. Keep native SDK numerical values without unit conversion,
rectification or external normalization. Physical input units and physical
electrode mapping have not been confirmed.

Filter using float64 input/state, once per sample, in time/channel/filter
order. Preserve state across uninterrupted blocks. Following initialization
or a recording discontinuity, recreate all filters, process the warm-up data,
and exclude the first 5,000 samples (10 seconds) from model windows. Discard
any window containing excluded samples or crossing a reset. Retain reset
events and raw history for replay. Do not reset just because a block changes.

Track B owns recording, replay, reset/warm-up enforcement, alignment and
window construction. The agreed interface uses 100-sample windows with a
50-sample hop, session-relative `[start,end)` intervals, and float32 CNN
tensors shaped `(N,8,100,1)`.

See the [fixture guide](../../../tests/fixtures/baseline_preprocessing/README.md)
for raw/filtered CSV pairs, independent reference provenance, numerical
tolerances, and a reproducible preprocessing ID. Four conformance tests cover
reference agreement, channel isolation, continuous chunk state, fresh reset
state, and fixture/configuration integrity. The fixture does not verify
Track B's dataset builder or the physiological appropriateness of filtering.
