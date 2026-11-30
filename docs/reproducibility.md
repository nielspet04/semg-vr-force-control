# Reproducing results

The demo is reproducible from `configs/demo.json`; its manifest captures the config, seed, Python/platform, package version, Git commit/dirty state, and artifact hashes. Identical seeds/configs produce identical samples and metrics in the same runtime; timestamps and run commands in manifests differ. Floating-point behavior across runtimes should be compared with appropriate tolerances.

For real experiments, extend the manifest with:

- Experiment/run ID and immutable input hashes or restricted storage references.
- Protocol version, calibration/model artifact IDs, all configuration files, random seed, split definition, and exclusions.
- Exact dependencies (`python -m pip freeze`), operating system, GPU/driver, device firmware, VR editor/build, and transport settings.
- Clock synchronization method, timestamp origins, sampling rates, dropped samples, and latency checks.
- Command/notebook entry point, expected outputs, artifact hashes, and analysis version.

A dirty working tree is recorded but not sufficient to reproduce uncommitted code: commit shareable code before study runs, or securely archive the exact source patch with the run. Use release tags for milestones after review.

## New run

1. Copy [the experiment template](../templates/experiment.md), state the question and success criteria, and select a new run ID.
2. Freeze code/configs and record provenance before collection or evaluation.
3. Write results into a new directory; do not overwrite earlier runs.
4. Validate completeness and quality; record failures and exclusions.
5. Link the run in the private registry (or public registry for synthetic/shareable runs), then write an interpretation distinguishing observation from speculation.
6. Regenerate a curated figure/table from source; record its generating command, inputs, units, and run IDs beside it.

Calibration and evaluation must use disjoint trials/blocks/sessions as specified by the analysis plan. Split recordings before creating overlapping windows. Fit normalization and preprocessing parameters on training data only. For user-specific claims and between-user claims, specify different splits explicitly.
