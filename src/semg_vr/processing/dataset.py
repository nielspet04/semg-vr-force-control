"""Build datasets from continuous schema-v1 recordings."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from semg_vr.processing import baseline_biquad, force_alignment
from semg_vr.processing.force_alignment import (
    ForceCoverageError, ForceSeries, normalize_force,
)

RATE = 500
WINDOW = 100
HOP = 50
WARMUP = 5000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_preprocessing(path):
    info = json.loads(Path(path).read_text(encoding="utf-8"))
    config = info["config"]
    canonical = json.dumps(
        config, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    ).encode("utf-8")
    require(
        info["preprocessing_id"]
        == "sha256:" + hashlib.sha256(canonical).hexdigest(),
        "Preprocessing ID does not match configuration",
    )

    expected = {
        "schema_version": 1,
        "implementation": baseline_biquad.__name__,
        "sampling_rate_hz": RATE,
        "sdk_channel_rows": list(range(8)),
        "processing_dtype": "float64",
        "cnn_dtype": "float32",
        "warmup_excluded_samples": WARMUP,
        "window_samples": WINDOW,
        "hop_samples": HOP,
        "window_interval": "[start,end)",
        "timestamp_domain": "session_relative_seconds",
        "filter_state":
            "zero_at_initialization_or_reset_continuous_between_uninterrupted_blocks",
    }
    for key, value in expected.items():
        require(config.get(key) == value, f"Unsupported preprocessing: {key}")

    filter_settings = [
        tuple(stage[key] for key in
              ("type", "frequency_hz", "q", "peak_gain_db"))
        for stage in config["filters"]
    ]
    require(
        filter_settings == [
            ("highpass", 4.5, 0.5, 0.0),
            ("notch", 50.0, 4.0, 0.0),
            ("lowpass", 100.0, 0.5, 0.0),
        ],
        "Unsupported filter settings",
    )
    source = Path(baseline_biquad.__file__).read_text(encoding="utf-8")
    require(
        hashlib.sha256(source.encode("utf-8")).hexdigest()
        == config["implementation_sha256_lf"],
        "Filter implementation differs from preprocessing configuration",
    )
    return info


def load_emg(session, metadata):
    names = ("raw", "sequence", "sample_time_s", "receive_time_s", "valid")
    parts = {name: [] for name in names}
    require(bool(metadata["emg_chunks"]), "No EMG chunks recorded")

    for filename in metadata["emg_chunks"]:
        with np.load(session / filename, allow_pickle=False) as chunk:
            raw = chunk["raw"]
            require(
                raw.ndim == 2 and raw.shape[1] == 8,
                f"Invalid EMG shape in {filename}",
            )
            for name in names[1:]:
                require(
                    chunk[name].shape == (len(raw),),
                    f"Invalid {name} shape in {filename}",
                )
            require(
                chunk["valid"].dtype == np.bool_,
                "EMG validity flags must be boolean",
            )
            for name in names:
                parts[name].append(chunk[name].copy())

    data = {name: np.concatenate(parts[name]) for name in names}
    raw = data["raw"].astype(np.float64)
    count = len(raw)
    require(count > 0, "Empty EMG recording")
    require(count == metadata["emg_sample_count"], "EMG sample count mismatch")
    require(np.isfinite(raw).all(), "Non-finite EMG samples")
    require(data["valid"].all(), "Invalid EMG: reset handling is not implemented")
    require(
        np.issubdtype(data["sequence"].dtype, np.integer)
        and np.all(np.diff(data["sequence"]) == 1),
        "EMG must be continuous; reset handling is not implemented",
    )

    times = data["sample_time_s"].astype(np.float64)
    expected_times = times[0] + np.arange(count) / RATE
    require(
        np.isfinite(times).all()
        and np.allclose(times, expected_times, rtol=0, atol=1e-9),
        "EMG timestamps must form one continuous 500 Hz segment",
    )
    require(
        np.isfinite(data["receive_time_s"]).all(),
        "Non-finite EMG receive timestamps",
    )
    return raw, float(times[0])


def load_blocks(path):
    with path.open(newline="", encoding="utf-8") as stream:
        blocks = list(csv.DictReader(stream))
    ids = set()
    for block in blocks:
        block["start_s"] = float(block["start_s"])
        block["end_s"] = float(block["end_s"])
        require(
            np.isfinite([block["start_s"], block["end_s"]]).all()
            and block["start_s"] < block["end_s"],
            "Invalid block interval",
        )
        require(
            block["split"] in {"train", "validation", "check", "exclude"},
            "Unknown block split",
        )
        require(
            bool(block["block_id"]) and block["block_id"] not in ids,
            "Block IDs must be nonempty and unique",
        )
        ids.add(block["block_id"])
    blocks.sort(key=lambda block: block["start_s"])
    require(
        all(a["end_s"] <= b["start_s"] for a, b in zip(blocks, blocks[1:])),
        "Recording blocks must not overlap",
    )
    return [block for block in blocks if block["split"] != "exclude"]


def build_dataset(session_directory, preprocessing_path):
    session = Path(session_directory)
    metadata = json.loads(
        (session / "metadata.json").read_text(encoding="utf-8")
    )
    require(metadata["schema_version"] == 1, "Unsupported session schema")
    require(metadata["complete"] is True, "Recording is incomplete")
    require(metadata["emg_rate_hz"] == RATE, "EMG rate must be 500 Hz")
    require(metadata["channel_order"] == list(range(8)), "Wrong channel order")
    require(metadata["force_units"] == "N", "Force must be recorded in N")
    require(
        metadata["timestamp_domain"] == "session_relative_seconds",
        "Unsupported timestamp domain",
    )
    preprocessing = load_preprocessing(preprocessing_path)
    zero = float(metadata["zero_n"])
    reference = float(metadata["reference_n"])
    normalize_force(0.0, zero, reference)

    raw, origin = load_emg(session, metadata)
    blocks = load_blocks(session / "events.csv")
    with (session / "force.csv").open(newline="", encoding="utf-8") as stream:
        force_rows = list(csv.DictReader(stream))
    require(
        len(force_rows) == metadata["force_sample_count"],
        "Force sample count mismatch",
    )
    require(
        all(row["valid"] in {"0", "1"} for row in force_rows),
        "Force validity flags must be 0 or 1",
    )
    force = ForceSeries(
        [float(row["sample_time_s"]) for row in force_rows],
        [float(row["force_n"]) for row in force_rows],
        [row["valid"] == "1" for row in force_rows],
    )

    filters = baseline_biquad.make_baseline_filters()
    filtered = np.empty_like(raw)
    for index, sample in enumerate(raw):
        for channel in range(8):
            value = float(sample[channel])
            for filter_ in filters:
                value = filter_.process(value, channel)
            filtered[index, channel] = value

    windows, means, labels = [], [], []
    starts, ends, block_ids, splits = [], [], [], []
    rejected = []
    for index in range(WARMUP, len(raw) - WINDOW + 1, HOP):
        start = origin + index / RATE
        end = origin + (index + WINDOW) / RATE
        matches = [
            block for block in blocks
            if block["start_s"] <= start and end <= block["end_s"]
        ]
        reason = None
        if len(matches) != 1:
            reason = "block_boundary_or_unassigned"
        else:
            try:
                mean = force.mean_over(start, end)
            except ForceCoverageError as error:
                reason = str(error)

        if reason is not None:
            rejected.append({"start_s": start, "end_s": end, "reason": reason})
            continue

        window = filtered[index:index + WINDOW].T[:, :, None].astype(np.float32)
        require(np.isfinite(window).all(), "Non-finite filtered CNN input")
        windows.append(window)
        means.append(mean)
        labels.append(normalize_force(mean, zero, reference))
        starts.append(start)
        ends.append(end)
        block_ids.append(matches[0]["block_id"])
        splits.append(matches[0]["split"])

    count = len(windows)
    arrays = {
        "X": np.stack(windows) if windows
             else np.empty((0, 8, WINDOW, 1), dtype=np.float32),
        "force_mean_n": np.asarray(means, dtype=np.float64),
        "y_normalized": np.asarray(labels, dtype=np.float64),
        "window_start_s": np.asarray(starts, dtype=np.float64),
        "window_end_s": np.asarray(ends, dtype=np.float64),
        "block_id": np.asarray(block_ids, dtype=str),
        "split": np.asarray(splits, dtype=str),
        "valid": np.ones(count, dtype=bool),
        "preprocessing_id": np.asarray(preprocessing["preprocessing_id"]),
        "zero_n": np.asarray(zero),
        "reference_n": np.asarray(reference),
        "session_id": np.asarray(metadata["session_id"]),
        "synthetic": np.asarray(metadata["synthetic"], dtype=bool),
    }
    inputs = ["metadata.json", "force.csv", "events.csv", *metadata["emg_chunks"]]
    report = {
        "builder_version": 1,
        "alignment": {
            "method": "linear_interpolation_time_weighted_mean",
            "max_gap_s": 0.2,
            "physiological_delay_s": 0.0,
            "implementation_sha256_lf": hashlib.sha256(
                Path(force_alignment.__file__).read_text(
                    encoding="utf-8"
                ).encode("utf-8")
            ).hexdigest(),
        },
        "accepted_windows": count,
        "warmup_excluded_samples": min(WARMUP, len(raw)),
        "rejection_counts": dict(Counter(row["reason"] for row in rejected)),
        "rejected_windows": rejected,
        "session_metadata": metadata,
        "preprocessing": preprocessing,
        "input_sha256": {
            filename: hashlib.sha256((session / filename).read_bytes()).hexdigest()
            for filename in inputs
        },
    }
    return arrays, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("session", type=Path)
    parser.add_argument("--preprocessing", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose an unused directory")
    arrays, report = build_dataset(args.session, args.preprocessing)
    args.output.mkdir(parents=True, exist_ok=False)
    np.savez_compressed(args.output / "windows.npz", **arrays)
    (args.output / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    print(f"Accepted windows: {report['accepted_windows']}")
    print(f"Rejections: {report['rejection_counts']}")


if __name__ == "__main__":
    main()
