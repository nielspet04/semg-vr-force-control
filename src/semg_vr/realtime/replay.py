"""Replay raw EMG and force using recorded arrival timing."""

import argparse
from collections import Counter
import csv
from dataclasses import dataclass, replace
import heapq
from itertools import chain
import json
import math
from pathlib import Path
import time

import numpy as np


@dataclass(frozen=True)
class ReplaySample:
    stream: str
    sequence: int
    sample_time_s: float
    recorded_receive_time_s: float
    values: tuple[float, ...]
    valid: bool
    units: str
    recorded_source: str
    synthetic: bool
    source: str = "replay"
    scheduled_elapsed_s: float | None = None
    emitted_elapsed_s: float = 0.0


def _emg_samples(session, metadata):
    count = 0
    for filename in metadata["emg_chunks"]:
        with np.load(session / filename, allow_pickle=False) as chunk:
            raw = chunk["raw"]
            if raw.ndim != 2 or raw.shape[1] != 8:
                raise ValueError("Replay expects eight raw EMG channels")
            for name in (
                "sequence", "sample_time_s", "receive_time_s", "valid"
            ):
                if chunk[name].shape != (len(raw),):
                    raise ValueError(f"Invalid EMG {name} shape")
            if chunk["valid"].dtype != np.bool_:
                raise ValueError("EMG validity flags must be boolean")
            if not np.issubdtype(chunk["sequence"].dtype, np.integer):
                raise ValueError("EMG sequence numbers must be integers")
            for index, values in enumerate(raw):
                count += 1
                yield ReplaySample(
                    stream="emg",
                    sequence=int(chunk["sequence"][index]),
                    sample_time_s=float(chunk["sample_time_s"][index]),
                    recorded_receive_time_s=float(chunk["receive_time_s"][index]),
                    values=tuple(float(value) for value in values),
                    valid=bool(chunk["valid"][index]),
                    units=metadata["emg_units"],
                    recorded_source=metadata["source"],
                    synthetic=metadata["synthetic"],
                )
    if count != metadata["emg_sample_count"]:
        raise ValueError("Replay EMG sample count mismatch")


def _force_samples(session, metadata):
    count = 0
    with (session / "force.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["valid"] not in {"0", "1"}:
                raise ValueError("Force validity flags must be 0 or 1")
            count += 1
            yield ReplaySample(
                stream="force",
                sequence=int(row["sequence"]),
                sample_time_s=float(row["sample_time_s"]),
                recorded_receive_time_s=float(row["receive_time_s"]),
                values=(float(row["force_n"]),),
                valid=row["valid"] == "1",
                units=metadata["force_units"],
                recorded_source=row["source"],
                synthetic=metadata["synthetic"],
            )
    if count != metadata["force_sample_count"]:
        raise ValueError("Replay force sample count mismatch")


def _ordered(samples):
    previous = None
    for sample in samples:
        arrival = sample.recorded_receive_time_s
        if not (
            math.isfinite(sample.sample_time_s) and math.isfinite(arrival)
        ):
            raise ValueError("Replay timestamps must be finite")
        if previous is not None and arrival < previous:
            raise ValueError("Recorded receive times moved backwards")
        previous = arrival
        yield sample


def replay_session(
    session_directory,
    speed=0.0,
    *,
    clock=time.monotonic,
    sleep=time.sleep,
):
    """Yield unchanged raw samples with separate replay delivery timing.

    speed=0: no waiting; speed=1: original arrival timing;
    speed=10: ten times faster. The first arrival is emitted immediately.
    This synchronous source reports delays caused by a slow consumer.
    """
    speed = float(speed)
    if not math.isfinite(speed) or speed < 0:
        raise ValueError("Replay speed must be finite and nonnegative")

    session = Path(session_directory)
    metadata = json.loads(
        (session / "metadata.json").read_text(encoding="utf-8")
    )
    if metadata["schema_version"] != 1 or metadata["complete"] is not True:
        raise ValueError("Replay requires a complete schema-v1 recording")
    if metadata["timestamp_domain"] != "session_relative_seconds":
        raise ValueError("Unsupported recording timestamp domain")
    if not isinstance(metadata["synthetic"], bool):
        raise ValueError("Recording must declare its synthetic status")

    emg = _ordered(_emg_samples(session, metadata))
    force = _ordered(_force_samples(session, metadata))
    records = heapq.merge(
        emg, force, key=lambda sample: sample.recorded_receive_time_s
    )
    try:
        first = next(records, None)
        if first is None:
            return

        first_arrival = first.recorded_receive_time_s
        started = clock()
        for sample in chain((first,), records):
            target = None
            if speed > 0:
                target = (
                    sample.recorded_receive_time_s - first_arrival
                ) / speed
                deadline = started + target
                remaining = deadline - clock()
                while remaining > 0:
                    sleep(remaining)
                    remaining = deadline - clock()

            yield replace(
                sample,
                scheduled_elapsed_s=target,
                emitted_elapsed_s=clock() - started,
            )
    finally:
        emg.close()
        force.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("session", type=Path)
    parser.add_argument("--speed", type=float, default=0.0)
    parser.add_argument("--show-force", action="store_true")
    args = parser.parse_args()
    counts = Counter()
    started = time.monotonic()
    for sample in replay_session(args.session, speed=args.speed):
        counts[sample.stream] += 1
        if (
            args.show_force
            and sample.stream == "force"
            and sample.sequence % 10 == 0
        ):
            print(
                f"sample={sample.sample_time_s:6.2f}s "
                f"force={sample.values[0]:7.2f} {sample.units} "
                f"replay={sample.emitted_elapsed_s:6.2f}s "
                f"valid={sample.valid}",
                flush=True,
            )
    print(f"Samples: {dict(counts)}")
    print(f"Wall time: {time.monotonic() - started:.3f}s")


if __name__ == "__main__":
    main()
