"""Generate a deterministic, offline synthetic recording."""

import argparse
import csv
import json
import subprocess
from pathlib import Path

import numpy as np


def record_dummy_session(output: Path, seed: int = 42) -> None:
    duration_s = 30
    emg_rate_hz = 500
    force_rate_hz = 10
    chunk_samples = 2500

    force_n = 80.0
    zero_n = 0.0
    reference_n = 200.0

    emg_count = duration_s * emg_rate_hz
    force_count = duration_s * force_rate_hz

    # Integer sample indices define the simulated sample times.
    emg_sequence = np.arange(emg_count, dtype=np.int64)
    emg_time_s = emg_sequence / emg_rate_hz

    force_sequence = np.arange(force_count, dtype=np.int64)
    force_time_s = force_sequence / force_rate_hz

    # Synthetic numbers only: these do not represent physical EMG units.
    rng = np.random.default_rng(seed)
    phase = 2 * np.pi * np.arange(8) / 8
    raw_emg = (
        100.0
        * np.sin(2 * np.pi * 40.0 * emg_time_s[:, None] + phase)
        + 5.0 * rng.standard_normal((emg_count, 8))
    ).astype(np.float64)

    # Refuse to overwrite an existing session.
    output.mkdir(parents=True, exist_ok=False)
    emg_directory = output / "emg"
    emg_directory.mkdir()

    chunk_files = []

    for chunk_number, start in enumerate(
        range(0, emg_count, chunk_samples)
    ):
        end = min(start + chunk_samples, emg_count)
        relative_path = f"emg/chunk_{chunk_number:05d}.npz"

        np.savez_compressed(
            output / relative_path,
            sequence=emg_sequence[start:end],
            sample_time_s=emg_time_s[start:end],
            # Simulated delivery has zero delay in this first fixture.
            receive_time_s=emg_time_s[start:end],
            raw=raw_emg[start:end],
            valid=np.ones(end - start, dtype=bool),
        )

        chunk_files.append(relative_path)

    with (output / "force.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "sequence",
            "sample_time_s",
            "receive_time_s",
            "force_n",
            "source",
            "valid",
        ])

        for sequence, timestamp in zip(
            force_sequence, force_time_s
        ):
            writer.writerow([
                int(sequence),
                float(timestamp),
                float(timestamp),
                force_n,
                "dummy",
                1,
            ])

    with (output / "events.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "block_id",
            "phase",
            "start_s",
            "end_s",
            "target_normalized",
            "split",
        ])

        writer.writerow([
            "warmup", "warmup", 0.0, 10.0, "", "exclude"
        ])
        writer.writerow([
            "train-001", "hold", 10.0, 30.0, 0.4, "train"
        ])

    repository = Path(__file__).resolve().parents[3]

    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=repository,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = None

    metadata = {
        "schema_version": 1,
        "session_id": output.name,
        "synthetic": True,
        "source": "dummy",
        "complete": True,
        "seed": seed,
        "git_revision": revision,
        "duration_s": duration_s,
        "timestamp_domain": "session_relative_seconds",
        "sample_timestamp_origin": "synthetic_sample_index",
        "receive_timestamp_origin": "synthetic_zero_delay_delivery",
        "generation_mode": "offline",
        "emg_rate_hz": emg_rate_hz,
        "force_rate_hz": force_rate_hz,
        "emg_sample_count": emg_count,
        "force_sample_count": force_count,
        "channel_order": list(range(8)),
        "emg_units": "synthetic_numbers_no_physical_units",
        "force_units": "N",
        "zero_n": zero_n,
        "reference_n": reference_n,
        "emg_chunks": chunk_files,
    }

    # Metadata is written last: a partial run lacks this completion record.
    (output / "metadata.json").write_text(
        json.dumps(metadata, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    print(f"Saved session: {output}")
    print(f"EMG samples: {emg_count}")
    print(f"Force samples: {force_count}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    arguments = parser.parse_args()

    record_dummy_session(arguments.output, arguments.seed)


if __name__ == "__main__":
    main()
