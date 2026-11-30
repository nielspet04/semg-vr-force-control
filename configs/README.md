# Configurations

Commit settings used to reproduce a run. `demo.json` belongs only to the synthetic demo; it does not specify a sensor rate, calibration procedure, or approved study parameters.

When integrating the baseline, add separate acquisition, processing, model, calibration, and task configurations. Include schema/version, units, seed, sampling/window sizes, filter settings, stream names, model identifier, split definition, and protocol version. Validate them before collecting samples. Keep device passwords, participant information, and machine-specific storage paths outside tracked configs.
