"""Force recording: round trips, integrity and failure manifests."""

import csv
import json
import math
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from semg_vr.acquisition.force_sources import ForceSample
from semg_vr.acquisition.force_worker import AcquisitionError
from semg_vr.acquisition import force_recorder as recorder

CONFIGURATION = {
    "source": "dummy",
    "synthetic": True,
    "force_units": "N",
    "timestamp_domain": "session_relative_seconds",
    "sampling_rate_hz": 10,
}


class FakeSource:
    def __init__(
        self, fail_after=None, invalid=False, idle=False
    ):
        self.fail_after = fail_after
        self.invalid = invalid
        self.idle = idle
        self.count = 0
        self.connected = False
        self.stopped = False
        self.closed = False

    def connect(self):
        self.connected = True

    def start(self):
        pass

    def read(self, timeout_s=0.1):
        if self.idle:
            time.sleep(timeout_s)
            return None

        if (
            self.fail_after is not None
            and self.count >= self.fail_after
        ):
            raise OSError("Simulated disconnection")

        sequence = self.count
        self.count += 1
        invalid = self.invalid and sequence == 2

        return ForceSample(
            sequence,
            sequence / 10,
            sequence / 10,
            float("nan") if invalid else 80.0 + sequence,
            "dummy",
            not invalid,
            True,
            "synthetic_nominal",
        )

    def stop(self):
        self.stopped = True

    def disconnect(self):
        self.closed = True


class ForceRecorderTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def record(self, source, name="recording", **kwargs):
        output = self.root / name
        report = recorder.record_force(
            source,
            output,
            CONFIGURATION,
            samples=5,
            **kwargs,
        )
        return output, report

    def test_round_trip_preserves_raw_invalid_measurements(self):
        source = FakeSource(invalid=True)
        output, report = self.record(source)
        metadata, verified, rows = (
            recorder.load_force_recording(output)
        )

        self.assertTrue(metadata["complete"])
        self.assertEqual(
            metadata["format"], "semg_vr.force_only"
        )
        self.assertEqual(report, verified)
        self.assertEqual(report["rows_saved"], 5)
        self.assertEqual(report["invalid_samples"], 1)
        self.assertEqual(
            [int(row["sequence"]) for row in rows],
            list(range(5)),
        )
        self.assertEqual(float(rows[1]["force_n"]), 81.0)
        self.assertTrue(
            math.isnan(float(rows[2]["force_n"]))
        )
        self.assertEqual(rows[2]["valid"], "0")
        self.assertEqual(
            rows[2]["timestamp_origin"], "synthetic_nominal"
        )
        self.assertEqual(
            report["worker"]["delivered"], 5
        )
        self.assertTrue(source.stopped and source.closed)

    def test_existing_recording_is_never_overwritten(self):
        output, _ = self.record(FakeSource())
        original = (output / "force.csv").read_bytes()
        second = FakeSource()

        with self.assertRaises(FileExistsError):
            recorder.record_force(
                second, output, CONFIGURATION, samples=5
            )

        self.assertFalse(second.connected)
        self.assertEqual(
            (output / "force.csv").read_bytes(), original
        )

    def test_source_failure_leaves_incomplete_recording(self):
        output = self.root / "failed"
        source = FakeSource(fail_after=2)

        with self.assertRaises(AcquisitionError):
            recorder.record_force(
                source, output, CONFIGURATION, samples=5
            )

        metadata = json.loads(
            (output / "metadata.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertFalse(metadata["complete"])
        self.assertEqual(metadata["status"], "failed")
        self.assertTrue((output / "force.csv").is_file())
        self.assertTrue((output / "report.json").is_file())
        self.assertTrue(source.stopped and source.closed)

        with self.assertRaisesRegex(ValueError, "incomplete"):
            recorder.load_force_recording(output)

    def test_write_failure_preserves_rows_and_marks_failure(self):
        original = recorder._write_sample

        def failing_write(writer, sample):
            if sample.sequence == 2:
                raise OSError("Simulated disk write failure")
            original(writer, sample)

        output = self.root / "disk-failure"
        source = FakeSource()

        with patch.object(
            recorder, "_write_sample",
            side_effect=failing_write,
        ):
            with self.assertRaisesRegex(OSError, "disk write"):
                recorder.record_force(
                    source, output, CONFIGURATION, samples=5
                )

        with (output / "force.csv").open(
            newline="", encoding="utf-8"
        ) as stream:
            rows = list(csv.DictReader(stream))

        self.assertEqual(len(rows), 2)
        metadata = json.loads(
            (output / "metadata.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertFalse(metadata["complete"])
        self.assertTrue(source.stopped and source.closed)

    def test_changed_artifacts_fail_verification(self):
        for artifact in ("force.csv", "report.json"):
            with self.subTest(artifact=artifact):
                output, _ = self.record(
                    FakeSource(), name=artifact
                )

                with (output / artifact).open("ab") as stream:
                    stream.write(b"\n")

                with self.assertRaisesRegex(ValueError, "checksum"):
                    recorder.load_force_recording(output)

    def test_idle_source_times_out_and_is_closed(self):
        source = FakeSource(idle=True)
        output = self.root / "idle"

        with self.assertRaisesRegex(
            TimeoutError, "no new samples"
        ):
            recorder.record_force(
                source,
                output,
                CONFIGURATION,
                samples=1,
                idle_timeout_s=0.02,
            )

        metadata = json.loads(
            (output / "metadata.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertFalse(metadata["complete"])
        self.assertTrue(source.stopped and source.closed)


if __name__ == "__main__":
    unittest.main()
