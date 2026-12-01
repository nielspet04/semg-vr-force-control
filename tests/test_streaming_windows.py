"""Streaming windows: independent reference, replay parity and resets."""

from contextlib import redirect_stdout
import csv
from io import StringIO
from pathlib import Path
import tempfile
import unittest

import numpy as np

from semg_vr.acquisition.dummy_session import record_dummy_session
from semg_vr.processing.dataset import build_dataset, load_preprocessing
from semg_vr.processing.streaming_windows import EMGWindowProcessor
from semg_vr.realtime.replay import replay_session

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/baseline_preprocessing"
PREPROCESSING = FIXTURE / "metadata.json"


class StreamingWindowTests(unittest.TestCase):
    def make_processor(self):
        info = load_preprocessing(PREPROCESSING)
        return EMGWindowProcessor(info["preprocessing_id"])

    def test_independent_filter_fixture_after_warmup(self):
        with (FIXTURE / "raw_filtered.csv").open(
            newline="", encoding="utf-8"
        ) as stream:
            rows = list(csv.DictReader(stream))

        raw = np.array([
            [float(row[f"raw_{channel}"]) for channel in range(8)]
            for row in rows
        ])
        expected = np.array([
            [float(row[f"filtered_{channel}"]) for channel in range(8)]
            for row in rows[:100]
        ]).T[:, :, None].astype(np.float32)

        # Zero input leaves the filters in zero state during warm-up.
        inputs = np.vstack((np.zeros((5000, 8)), raw))
        processor = self.make_processor()
        windows = []

        for index, values in enumerate(inputs):
            window = processor.push(index, index / 500, values)
            if window is not None:
                self.assertEqual(index, 5099)
                windows.append(window)

        self.assertEqual(len(windows), 1)
        window = windows[0]
        np.testing.assert_array_equal(window.tensor, expected)
        self.assertEqual(window.tensor.dtype, np.dtype("float32"))
        self.assertEqual(window.start_sequence, 5000)
        self.assertEqual(window.end_sequence_exclusive, 5100)
        self.assertAlmostEqual(window.start_s, 10.0)
        self.assertAlmostEqual(window.end_s, 10.2)

    def test_replay_windows_match_dataset(self):
        with tempfile.TemporaryDirectory() as temporary:
            session = Path(temporary) / "ramps"
            with redirect_stdout(StringIO()):
                record_dummy_session(session, scenario="ramps")

            arrays, _ = build_dataset(session, PREPROCESSING)
            processor = self.make_processor()
            windows = {}

            for sample in replay_session(session):
                if sample.stream != "emg":
                    continue
                window = processor.push(
                    sample.sequence, sample.sample_time_s,
                    sample.values, valid=sample.valid,
                )
                if window is not None:
                    windows[(window.start_s, window.end_s)] = window

            self.assertEqual(len(windows), 199)
            self.assertEqual(len(arrays["X"]), 197)

            for index, (start, end) in enumerate(zip(
                arrays["window_start_s"], arrays["window_end_s"]
            )):
                window = windows[(float(start), float(end))]
                np.testing.assert_array_equal(
                    window.tensor, arrays["X"][index]
                )
                self.assertEqual(
                    window.preprocessing_id,
                    arrays["preprocessing_id"].item(),
                )

    def test_gap_requires_reset_and_restarts_warmup(self):
        processor = self.make_processor()
        processor.push(0, 0.0, np.ones(8))

        with self.assertRaisesRegex(ValueError, "continuous"):
            processor.push(2, 0.004, np.ones(8))
        with self.assertRaisesRegex(RuntimeError, "reset"):
            processor.push(1, 0.002, np.ones(8))

        processor.reset()
        window = None
        for index in range(5100):
            window = processor.push(
                10000 + index, 20.0 + index / 500, np.zeros(8)
            )
            if index < 5099:
                self.assertIsNone(window)

        self.assertIsNotNone(window)
        self.assertEqual(window.start_sequence, 15000)
        self.assertAlmostEqual(window.start_s, 30.0)
        self.assertAlmostEqual(window.end_s, 30.2)
        np.testing.assert_array_equal(
            window.tensor, np.zeros((8, 100, 1))
        )


if __name__ == "__main__":
    unittest.main()
