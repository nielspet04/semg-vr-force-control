"""Read Track B builder-v2 exports and run Track A without changing splits."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from semg_vr.calibration.dataset import (
    Block, SessionDataset, WindowInfo, require, validate_dataset,
)
from semg_vr.models.feature_extraction import file_sha256
from semg_vr.processing.dataset import load_blocks, load_emg, load_preprocessing


SPLIT_MAP = {
    "train": "train",
    "validation": "validation",
    "check": "final_check",
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_track_b(
    session_directory,
    export_directory,
    preprocessing_path,
    *,
    participant_id: str,
    expected_session_id: str,
):
    """Return ValidationResult; source recording files must still be available.

    Supported export: Track B builder_version=2, continuous schema-v1 session.
    No filtering or label recomputation is performed.

    Real sessions require participant_id in the original session metadata.
    Synthetic sessions may receive an explicit identity from the caller.
    Source sample ranges are recovered from the verified continuous recording.

    Source hashes establish file consistency, not authenticity. The export's
    own checksum is recorded for provenance; the builder does not provide an
    independent reference checksum for its derived arrays.
    """
    session = Path(session_directory).resolve()
    export = Path(export_directory).resolve()
    report_path = export / "report.json"
    windows_path = export / "windows.npz"
    report = read_json(report_path)
    metadata = read_json(session / "metadata.json")
    approved = load_preprocessing(preprocessing_path)

    require(report.get("builder_version") == 2, "Unsupported Track B builder")
    require(metadata.get("schema_version") == 1, "Unsupported session schema")
    require(metadata.get("complete") is True, "Session is incomplete")
    require(metadata.get("session_id") == expected_session_id,
            "Session identity mismatch")
    require(isinstance(participant_id, str) and bool(participant_id.strip()),
            "An explicit participant ID is required")
    require(type(metadata.get("synthetic")) is bool,
            "Missing boolean synthetic designation")

    recorded_participant = metadata.get("participant_id")
    if recorded_participant is not None:
        require(recorded_participant == participant_id,
                "Participant identity mismatch")
    else:
        require(metadata["synthetic"],
                "Real sessions require participant_id in source metadata")

    require(report.get("session_metadata") == metadata,
            "Report/session metadata mismatch")
    require(metadata.get("emg_rate_hz") == 500
            and metadata.get("channel_order") == list(range(8))
            and metadata.get("force_units") == "N"
            and metadata.get("timestamp_domain") == "session_relative_seconds",
            "Unsupported source channels, units, rate or timestamps")
    require(
        report["preprocessing"]["preprocessing_id"]
        == approved["preprocessing_id"]
        and report["preprocessing"]["config"] == approved["config"],
        "Report preprocessing mismatch",
    )

    chunks = metadata["emg_chunks"]
    require(isinstance(chunks, list) and bool(chunks)
            and all(isinstance(name, str) for name in chunks)
            and len(chunks) == len(set(chunks)),
            "Invalid source chunk manifest")

    names = {"metadata.json", "events.csv", "force.csv", *chunks}
    hashes = report["input_sha256"]
    require(set(hashes) == names, "Source hash manifest is incomplete")
    for name in sorted(names):
        path = (session / name).resolve()
        require(path.is_relative_to(session),
                "Source path leaves session directory")
        require(file_sha256(path) == hashes[name],
                f"Source checksum mismatch: {name}")

    with np.load(windows_path, allow_pickle=False) as archive:
        arrays = {key: archive[key].copy() for key in archive.files}

    scalar_fields = (
        "session_id", "synthetic", "preprocessing_id", "zero_n", "reference_n",
    )
    row_fields = (
        "force_mean_n", "y_normalized", "window_start_s",
        "window_end_s", "block_id", "split", "valid",
    )
    required = {"X", *scalar_fields, *row_fields}
    require(required.issubset(arrays), "Missing required NPZ fields")

    for key in scalar_fields:
        require(arrays[key].shape == (), f"{key} must be scalar")

    n = len(arrays["X"])
    require(n == report["accepted_windows"], "Report/NPZ row count mismatch")
    for key in row_fields:
        require(arrays[key].shape == (n,), f"Unaligned NPZ field: {key}")

    require(arrays["valid"].dtype == np.bool_, "valid must be boolean")
    require(arrays["synthetic"].dtype == np.bool_, "synthetic must be boolean")
    require(arrays["block_id"].dtype.kind == "U"
            and arrays["split"].dtype.kind == "U",
            "Block/split IDs must be Unicode strings")
    require(arrays["session_id"].item() == expected_session_id,
            "NPZ session identity mismatch")
    require(arrays["synthetic"].item() == metadata["synthetic"],
            "NPZ synthetic designation mismatch")
    require(arrays["preprocessing_id"].item() == approved["preprocessing_id"],
            "NPZ preprocessing mismatch")
    require(arrays["zero_n"].item() == metadata["zero_n"]
            and arrays["reference_n"].item() == metadata["reference_n"],
            "NPZ force calibration mismatch")

    # Track B currently supports exactly one continuous recording segment.
    _, times, sequences = load_emg(session, metadata)
    starts = arrays["window_start_s"]
    ends = arrays["window_end_s"]

    require(starts.dtype == np.float64 and ends.dtype == np.float64,
            "Window timestamps must be float64")
    require(np.isfinite(starts).all() and np.isfinite(ends).all(),
            "Nonfinite window timestamps")

    positions = (starts - times[0]) * 500
    require(np.all(positions >= 5000)
            and np.all(positions + 100 <= len(times)),
            "Window touches warm-up or falls outside source recording")
    offsets = np.rint(positions).astype(np.int64)
    require(np.allclose(starts, times[0] + offsets / 500, rtol=0, atol=1e-9)
            and np.allclose(ends, times[0] + (offsets + 100) / 500,
                            rtol=0, atol=1e-9)
            and np.all((offsets - 5000) % 50 == 0),
            "Window does not match the baseline sample/hop grid")

    blocks = tuple(
        Block(b["block_id"], SPLIT_MAP[b["split"]], b["start_s"], b["end_s"])
        for b in load_blocks(session / "events.csv")
    )

    source_id = "continuous-recording"
    manifest = json.dumps(
        hashes, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")

    rows = []
    for index, offset in enumerate(offsets):
        split = str(arrays["split"][index])
        require(split in SPLIT_MAP, f"Unknown exported split: {split}")
        first_sample = int(sequences[offset])
        valid = bool(arrays["valid"][index])

        rows.append(WindowInfo(
            example_id=f"{expected_session_id}:{first_sample}",
            participant_id=participant_id,
            session_id=expected_session_id,
            block_id=str(arrays["block_id"][index]),
            split=SPLIT_MAP[split],
            source_id=source_id,
            start_sample=first_sample,
            end_sample=first_sample + 100,
            quality_valid=valid,
            quality_flags=() if valid else ("track_b_valid_false",),
        ))

    data = SessionDataset(
        schema_version=1,
        participant_id=participant_id,
        session_id=expected_session_id,
        synthetic=metadata["synthetic"],
        reference_N=float(metadata["reference_n"]),
        zero_offset_N=float(metadata["zero_n"]),
        preprocessing_id=approved["preprocessing_id"],
        preprocessing_config=approved["config"],
        provenance={
            "builder_version": "track-a-adapter-v1/track-b-builder-2",
            "alignment_config": report["alignment"],
            "sources": {
                source_id: {
                    "sha256": hashlib.sha256(manifest).hexdigest(),
                    "hash_convention": "sha256_of_canonical_input_hash_manifest",
                    "input_sha256": hashes,
                },
            },
            "participant_identity_origin": (
                "source_metadata" if recorded_participant is not None
                else "explicit_synthetic_assignment"
            ),
            "windows_npz_sha256": file_sha256(windows_path),
            "report_json_sha256": file_sha256(report_path),
            "track_b_report": report,
        },
        blocks=blocks,
        rows=tuple(rows),
        windows=arrays["X"],
        force_N=arrays["force_mean_n"],
        targets_normalized=arrays["y_normalized"],
        intervals_s=np.column_stack([starts, ends]),
    )

    return validate_dataset(
        data,
        expected_participant_id=participant_id,
        expected_session_id=expected_session_id,
        expected_preprocessing_config=approved["config"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--export", type=Path, required=True)
    parser.add_argument("--preprocessing", type=Path, required=True)
    parser.add_argument("--participant", required=True)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--cnn", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--bundle-root", type=Path,
                        help="Save a unique model bundle under this ignored/private directory")
    args = parser.parse_args()

    checked = load_track_b(
        args.session, args.export, args.preprocessing,
        participant_id=args.participant,
        expected_session_id=args.session_id,
    )
    print(json.dumps({"track_a_validation": checked.report()}, indent=2))
    print(json.dumps({
        "track_b_rejection_counts": checked.dataset.provenance[
            "track_b_report"
        ]["rejection_counts"],
    }, indent=2))
    if not checked.dataset.rows:
        parser.error("No valid examples remain")

    from semg_vr.models.feature_extraction import extract_features
    from semg_vr.models.training import train_candidate

    approved = load_preprocessing(args.preprocessing)
    features = extract_features(
        checked, args.cnn,
        expected_preprocessing_id=approved["preprocessing_id"],
        batch_size=args.batch_size,
    )
    candidate = train_candidate(
        features, expected_participant_id=args.participant,
    )

    bundle_path = None
    if args.bundle_root is not None:
        from semg_vr.models.bundle import create_bundle, save_bundle
        bundle_path = save_bundle(create_bundle(candidate), args.bundle_root)

    print(json.dumps({
        "synthetic": checked.dataset.synthetic,
        "feature_shape": list(features.features.shape),
        "training_block_ids": candidate.metadata["training_block_ids"],
        "validation_block_ids": candidate.metadata["validation_block_ids"],
        "reserved_final_check_block_ids": candidate.metadata[
            "reserved_final_check_block_ids"
        ],
        "converged": candidate.metadata["converged"],
        "training_warnings": candidate.metadata["training_warnings"],
        "validation_metrics": candidate.validation_metrics,
        "scope": (
            "Synthetic integration only; not real EMG accuracy."
            if checked.dataset.synthetic
            else "Validation-block results for this recording only."
        ),
        "artifacts_saved": bundle_path is not None,
        "bundle_path": str(bundle_path.resolve()) if bundle_path else None,
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
