"""Persist a force-only acquisition with explicit completion status."""

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time

from semg_vr.acquisition import force_sources, force_worker
from semg_vr.acquisition.force_sources import (
    DummyForceSource, SessionClock,
)
from semg_vr.acquisition.force_worker import ForceAcquisitionWorker

FIELDS = (
    "sequence", "sample_time_s", "receive_time_s", "force_n",
    "source", "valid", "synthetic", "timestamp_origin",
)


def _atomic_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _describe(error):
    return None if error is None else {
        "type": type(error).__name__,
        "message": str(error),
    }


def _rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Unexpected force CSV columns")
        rows = list(reader)

    for row in rows:
        if (
            None in row
            or any(value is None for value in row.values())
        ):
            raise ValueError("Incomplete force CSV row")

        int(row["sequence"])
        float(row["force_n"])

        if not all(
            math.isfinite(float(row[key]))
            for key in ("sample_time_s", "receive_time_s")
        ):
            raise ValueError("Non-finite force timestamps")

        if (
            row["valid"] not in {"0", "1"}
            or row["synthetic"] not in {"0", "1"}
        ):
            raise ValueError("Invalid force CSV flags")

    return rows


def _write_sample(writer, sample):
    row = asdict(sample)
    row["valid"] = int(sample.valid)
    row["synthetic"] = int(sample.synthetic)
    writer.writerow(row)


def _provenance():
    paths = [
        Path(__file__),
        Path(force_sources.__file__),
        Path(force_worker.__file__),
    ]
    hashes = {
        path.name: (
            hashlib.sha256(
                path.read_text(encoding="utf-8").encode("utf-8")
            ).hexdigest()
            if path.is_file() else None
        )
        for path in paths
    }

    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parents[3],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = None

    return {
        "git_revision": revision,
        "code_sha256_lf": hashes,
    }


def load_force_recording(directory):
    directory = Path(directory)
    metadata = json.loads(
        (directory / "metadata.json").read_text(
            encoding="utf-8"
        )
    )

    if (
        metadata.get("format") != "semg_vr.force_only"
        or metadata.get("format_version") != 1
    ):
        raise ValueError("Unsupported force recording format")

    if metadata.get("complete") is not True:
        raise ValueError(
            "Force recording is incomplete or failed"
        )

    if (
        _sha256(directory / "report.json")
        != metadata["report_sha256"]
    ):
        raise ValueError("Report checksum mismatch")

    report = json.loads(
        (directory / "report.json").read_text(
            encoding="utf-8"
        )
    )

    if (
        _sha256(directory / "force.csv")
        != report["force_csv_sha256"]
    ):
        raise ValueError("Force CSV checksum mismatch")

    rows = _rows(directory / "force.csv")
    if len(rows) != report["rows_saved"]:
        raise ValueError("Saved force row count mismatch")

    return metadata, report, rows


def record_force(
    source, output, source_configuration, *,
    samples=20, queue_capacity=128, flush_every=10,
    idle_timeout_s=2.0,
):
    output = Path(output)
    configuration = dict(source_configuration)

    if (
        configuration.get("force_units") != "N"
        or configuration.get("timestamp_domain")
        != "session_relative_seconds"
        or not isinstance(configuration.get("synthetic"), bool)
        or not configuration.get("source")
    ):
        raise ValueError(
            "Source configuration must declare units, clock and source"
        )

    json.dumps(configuration, allow_nan=False)

    if (
        isinstance(flush_every, bool)
        or not isinstance(flush_every, int)
        or flush_every < 1
    ):
        raise ValueError(
            "flush_every must be a positive integer"
        )
    if (
        not math.isfinite(idle_timeout_s)
        or idle_timeout_s <= 0
    ):
        raise ValueError(
            "Idle timeout must be finite and positive"
        )

    worker = ForceAcquisitionWorker(
        source,
        queue_capacity=queue_capacity,
        sample_limit=samples,
    )
    output.mkdir(parents=True, exist_ok=False)

    metadata_path = output / "metadata.json"
    csv_path = output / "force.csv"
    metadata = {
        "format": "semg_vr.force_only",
        "format_version": 1,
        "recording_id": output.name,
        "complete": False,
        "status": "recording",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "configuration_snapshot": "before_acquisition",
        "source_configuration": configuration,
        "requested_samples": samples,
        "queue_capacity": queue_capacity,
        "flush_every": flush_every,
        "idle_timeout_s": idle_timeout_s,
        "provenance": _provenance(),
    }
    _atomic_json(metadata_path, metadata)

    written = 0
    failure = None
    shutdown_error = None

    try:
        with csv_path.open(
            "x", newline="", encoding="utf-8"
        ) as stream:
            writer = csv.DictWriter(
                stream, fieldnames=FIELDS
            )
            writer.writeheader()
            stream.flush()

            worker.start()
            last_delivery = time.monotonic()

            while True:
                try:
                    sample = worker.get(
                        min(0.25, idle_timeout_s)
                    )
                except TimeoutError:
                    if (
                        time.monotonic() - last_delivery
                        >= idle_timeout_s
                    ):
                        raise TimeoutError(
                            "Force recording received no new samples"
                        )
                    continue
                except StopIteration:
                    break

                if (
                    sample.source != configuration["source"]
                    or sample.synthetic
                    != configuration["synthetic"]
                ):
                    raise ValueError(
                        "Sample source differs from selected source"
                    )

                _write_sample(writer, sample)
                written += 1
                last_delivery = time.monotonic()

                if written % flush_every == 0:
                    stream.flush()

            stream.flush()
            os.fsync(stream.fileno())

    except BaseException as error:
        failure = error

    finally:
        try:
            worker.stop(raise_on_error=False)
        except BaseException as error:
            shutdown_error = error

    readback_error = None
    rows = None

    try:
        rows = _rows(csv_path)
    except Exception as error:
        readback_error = error

    stats = worker.stats

    if failure is None:
        failure = (
            shutdown_error
            or (worker.errors[0] if worker.errors else None)
            or readback_error
        )

    if failure is None and not (
        stats["finished"]
        and not stats["failed"]
        and stats["queued_remaining"] == 0
        and written == len(rows) == samples
        and stats["read"]
        == stats["queued"]
        == stats["delivered"]
        == written
    ):
        failure = RuntimeError(
            "Acquisition and saved-row counts disagree"
        )

    count = None if rows is None else len(rows)
    invalid = None if rows is None else sum(
        row["valid"] != "1"
        or not math.isfinite(float(row["force_n"]))
        for row in rows
    )

    report = {
        "rows_written": written,
        "rows_saved": count,
        "invalid_samples": invalid,
        "worker": stats,
        "error": _describe(failure),
        "shutdown_error": _describe(shutdown_error),
        "readback_error": _describe(readback_error),
        "worker_errors": [
            _describe(error) for error in worker.errors
        ],
        "force_csv_sha256": (
            _sha256(csv_path) if csv_path.is_file() else None
        ),
    }
    _atomic_json(output / "report.json", report)

    metadata.update({
        "complete": failure is None,
        "status": (
            "complete" if failure is None
            else "interrupted"
            if isinstance(failure, KeyboardInterrupt)
            else "failed"
        ),
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "saved_samples": count,
        "report_sha256": _sha256(output / "report.json"),
    })

    # Commit the completion marker after the data and report.
    _atomic_json(metadata_path, metadata)

    if failure is not None:
        raise failure

    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify", type=Path)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument(
        "--scenario",
        choices=["constant", "ramps"],
        default="constant",
    )
    args = parser.parse_args()

    if args.verify is not None:
        _, report, _ = load_force_recording(args.verify)
        print(f"Verified force rows: {report['rows_saved']}")
        print(
            f"Invalid measurements: {report['invalid_samples']}"
        )
        return

    if args.output is None:
        parser.error("--output is required when recording")

    clock = SessionClock()
    source = DummyForceSource(
        clock.now_s, scenario=args.scenario
    )
    report = record_force(
        source,
        args.output,
        source.configuration(),
        samples=args.samples,
    )
    print(f"Saved force rows: {report['rows_saved']}")
    print(f"Recording: {args.output}")


if __name__ == "__main__":
    main()
