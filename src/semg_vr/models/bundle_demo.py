"""Synthetic Track B -> actual frozen CNN -> train/save/reload/predict demo.

Requires the local CNN weights. This verifies integration, not EMG accuracy.
"""

import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path

import numpy as np

from semg_vr.acquisition.dummy_session import record_dummy_session
from semg_vr.calibration.track_b import load_track_b
from semg_vr.models.bundle import create_bundle, load_bundle, save_bundle
from semg_vr.models.feature_extraction import extract_features
from semg_vr.models.prediction import ForcePredictor
from semg_vr.models.training import train_candidate
from semg_vr.processing.dataset import build_dataset, load_preprocessing


def run_demo(output: Path, cnn: Path, preprocessing: Path) -> dict:
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    session = output / "training-session"
    inference_session = output / "inference-session"
    with redirect_stdout(StringIO()):
        record_dummy_session(session, seed=42, scenario="ramps")
        record_dummy_session(inference_session, seed=43, scenario="ramps")
    arrays, report = build_dataset(session, preprocessing)
    export = output / "export"
    export.mkdir()
    np.savez_compressed(export / "windows.npz", **arrays)
    (export / "report.json").write_text(json.dumps(report, allow_nan=False), encoding="utf-8")
    participant = "SYNTHETIC-DEMO-001"
    approved = load_preprocessing(preprocessing)
    validated = load_track_b(
        session, export, preprocessing,
        participant_id=participant, expected_session_id=session.name,
    )
    features = extract_features(
        validated, cnn, expected_preprocessing_id=approved["preprocessing_id"], batch_size=32,
    )
    candidate = train_candidate(features, expected_participant_id=participant)
    bundle = create_bundle(candidate)
    # A separately generated recording supplies new preprocessed windows.
    # Its force labels are never passed to either predictor or used in fitting.
    incoming, _ = build_dataset(inference_session, preprocessing)
    windows = incoming["X"][:8]
    before = ForcePredictor(bundle, cnn, expected_participant_id=participant).predict(
        windows, preprocessing_config=approved["config"], batch_size=4,
    )
    saved = save_bundle(bundle, output / "bundles")
    reloaded = load_bundle(saved)
    after = ForcePredictor(reloaded, cnn, expected_participant_id=participant).predict(
        windows, preprocessing_config=approved["config"], batch_size=4,
    )
    rtol, atol = 1e-10, 1e-12
    np.testing.assert_allclose(before.normalized_force, after.normalized_force, rtol=rtol, atol=atol)
    np.testing.assert_allclose(before.zero_corrected_force_N, after.zero_corrected_force_N,
                               rtol=rtol, atol=atol)
    result = {
        "scope": "Synthetic integration only; not real EMG accuracy or legacy reproduction.",
        "bundle_path": str(saved.resolve()),
        "bundle_id": reloaded.bundle_id,
        "accepted_windows": len(features.dataset.rows),
        "training_windows": candidate.metadata["training_rows"],
        "validation_windows": candidate.metadata["validation_rows"],
        "prediction_windows": len(windows),
        "equivalence_tolerance": {"rtol": rtol, "atol": atol},
        "max_normalized_reload_difference": float(np.max(np.abs(
            before.normalized_force - after.normalized_force))),
        "normalized_force": after.normalized_force.tolist(),
        "zero_corrected_force_N": after.zero_corrected_force_N.tolist(),
        "reference_N": reloaded.metadata["reference_N"],
        "zero_offset_N": reloaded.metadata["zero_offset_N"],
        "validation_metrics": candidate.validation_metrics,
        "training_warnings": candidate.metadata["training_warnings"],
    }
    (output / "demo-report.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New ignored/private run directory")
    parser.add_argument("--cnn", type=Path, required=True)
    parser.add_argument("--preprocessing", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run_demo(args.output, args.cnn, args.preprocessing), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
