"""Check replay data preservation and arrival-based pacing."""

from contextlib import redirect_stdout
import csv
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from semg_vr.acquisition.dummy_session import record_dummy_session
from semg_vr.realtime.replay import replay_session


def small_session(directory, arrivals=(2.0, 2.1, 2.4)):
    session = directory / "small"
    (session / "emg").mkdir(parents=True)
    np.savez_compressed(
        session / "emg/chunk.npz",
        raw=np.arange(24, dtype=np.float64).reshape(3, 8),
        sequence=np.arange(3, dtype=np.int64),
        sample_time_s=np.array([2.0, 2.002, 2.004]),
        receive_time_s=np.array(arrivals),
        valid=np.ones(3, dtype=bool),
    )
    with (session / "force.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "sequence", "sample_time_s", "receive_time_s",
            "force_n", "source", "valid",
        ])
        writer.writerow([0, 1.9, 2.05, 80, "dummy", 1])
        writer.writerow([1, 2.0, 2.2, 90, "dummy", 1])
    metadata = {
        "schema_version": 1,
        "complete": True,
        "synthetic": True,
        "timestamp_domain": "session_relative_seconds",
        "source": "dummy",
        "emg_units": "synthetic_numbers_no_physical_units",
        "force_units": "N",
        "emg_sample_count": 3,
        "force_sample_count": 2,
        "emg_chunks": ["emg/chunk.npz"],
    }
    (session / "metadata.json").write_text(
        json.dumps(metadata), encoding="utf-8"
    )
    return session


class ReplayTests(unittest.TestCase):
    def test_fast_replay_preserves_recorded_samples(self):
        with tempfile.TemporaryDirectory() as temporary:
            session = Path(temporary) / "ramps"
            with redirect_stdout(StringIO()):
                record_dummy_session(session, scenario="ramps")

            def unexpected_sleep(seconds):
                self.fail("Unpaced replay must not sleep")

            samples = list(replay_session(
                session, speed=0, sleep=unexpected_sleep
            ))
            emg = [sample for sample in samples if sample.stream == "emg"]
            force = [sample for sample in samples if sample.stream == "force"]
            self.assertEqual(len(emg), 15000)
            self.assertEqual(len(force), 300)
            self.assertTrue(all(
                sample.source == "replay" for sample in samples
            ))
            self.assertTrue(all(
                sample.recorded_source == "dummy" for sample in samples
            ))
            self.assertTrue(all(sample.synthetic for sample in samples))
            self.assertTrue(all(sample.valid for sample in samples))

            arrivals = [
                sample.recorded_receive_time_s for sample in samples
            ]
            self.assertTrue(np.all(np.diff(arrivals) >= 0))

            metadata = json.loads(
                (session / "metadata.json").read_text(encoding="utf-8")
            )
            raw_parts = []
            for filename in metadata["emg_chunks"]:
                with np.load(
                    session / filename, allow_pickle=False
                ) as chunk:
                    raw_parts.append(chunk["raw"].copy())

            np.testing.assert_array_equal(
                np.array([sample.values for sample in emg]),
                np.concatenate(raw_parts),
            )
            np.testing.assert_array_equal(
                [sample.sample_time_s for sample in emg],
                np.arange(15000) / 500,
            )
            np.testing.assert_array_equal(
                [sample.sequence for sample in emg], np.arange(15000)
            )

            with (session / "force.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                rows = list(csv.DictReader(stream))

            np.testing.assert_array_equal(
                [sample.values[0] for sample in force],
                [float(row["force_n"]) for row in rows],
            )
            np.testing.assert_array_equal(
                [sample.sample_time_s for sample in force],
                [float(row["sample_time_s"]) for row in rows],
            )

    def test_pacing_uses_arrivals_and_absolute_deadlines(self):
        class FakeClock:
            now = 100.0

            def clock(self):
                return self.now

            def sleep(self, seconds):
                self.now += seconds

        with tempfile.TemporaryDirectory() as temporary:
            session = small_session(Path(temporary))
            fake = FakeClock()
            samples = []

            for sample in replay_session(
                session, speed=2, clock=fake.clock, sleep=fake.sleep
            ):
                samples.append(sample)
                fake.now += 0.01

            expected = [0.0, 0.025, 0.05, 0.1, 0.2]
            np.testing.assert_allclose(
                [sample.scheduled_elapsed_s for sample in samples],
                expected, rtol=0, atol=1e-12,
            )
            np.testing.assert_allclose(
                [sample.emitted_elapsed_s for sample in samples],
                expected, rtol=0, atol=1e-12,
            )
            self.assertEqual(
                [sample.stream for sample in samples],
                ["emg", "force", "emg", "force", "emg"],
            )
            self.assertEqual(
                [sample.sample_time_s for sample in samples],
                [2.0, 1.9, 2.002, 2.0, 2.004],
            )

    def test_backwards_arrival_times_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            session = small_session(
                Path(temporary), arrivals=(2.0, 2.4, 2.1)
            )
            with self.assertRaisesRegex(ValueError, "moved backwards"):
                list(replay_session(session))


if __name__ == "__main__":
    unittest.main()
