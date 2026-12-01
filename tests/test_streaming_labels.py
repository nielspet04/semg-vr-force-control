"""Online force labels: parity, delayed data, faults and bounded buffers."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

import numpy as np

from semg_vr.acquisition.dummy_session import record_dummy_session
from semg_vr.processing.dataset import build_dataset, load_preprocessing
from semg_vr.processing.streaming_labels import (
    StreamingLabeler, labelled_replay,
)
from semg_vr.processing.streaming_windows import EMGWindow

ROOT = Path(__file__).resolve().parents[1]
PREPROCESSING = ROOT / "tests/fixtures/baseline_preprocessing/metadata.json"


class StreamingLabelTests(unittest.TestCase):
    def setUp(self):
        self.preprocessing_id = load_preprocessing(
            PREPROCESSING
        )["preprocessing_id"]
        self.blocks = [{
            "block_id": "train",
            "split": "train",
            "start_s": 0.0,
            "end_s": 100.0,
        }]

    def make_labeler(self, **kwargs):
        return StreamingLabeler(
            self.blocks, self.preprocessing_id,
            0.0, 200.0, **kwargs,
        )

    def window(self, start=0.0):
        return EMGWindow(
            tensor=np.zeros((8, 100, 1), dtype=np.float32),
            start_s=start,
            end_s=start + 0.2,
            start_sequence=round(start * 500),
            end_sequence_exclusive=round(start * 500) + 100,
            preprocessing_id=self.preprocessing_id,
        )

    def test_streamed_labels_match_offline_dataset(self):
        with tempfile.TemporaryDirectory() as temporary:
            session = Path(temporary) / "ramps"
            with redirect_stdout(StringIO()):
                record_dummy_session(session, scenario="ramps")

            expected, _ = build_dataset(session, PREPROCESSING)
            decisions = list(labelled_replay(session, PREPROCESSING))
            accepted = [item for item in decisions if item.valid]
            rejected = [
                item.reason for item in decisions if not item.valid
            ]

            self.assertEqual(len(accepted), 197)
            self.assertCountEqual(
                rejected,
                [
                    "block_boundary_or_unassigned",
                    "missing_force_coverage",
                ],
            )
            np.testing.assert_array_equal(
                np.stack([item.window.tensor for item in accepted]),
                expected["X"],
            )

            for attribute, key in [
                ("force_mean_n", "force_mean_n"),
                ("y_normalized", "y_normalized"),
                ("block_id", "block_id"),
                ("split", "split"),
            ]:
                np.testing.assert_array_equal(
                    [getattr(item, attribute) for item in accepted],
                    expected[key],
                )

            np.testing.assert_array_equal(
                [item.window.start_s for item in accepted],
                expected["window_start_s"],
            )
            np.testing.assert_array_equal(
                [item.window.end_s for item in accepted],
                expected["window_end_s"],
            )
            np.testing.assert_allclose(
                [item.ready_at_s for item in accepted],
                expected["window_end_s"],
                rtol=0, atol=1e-12,
            )

    def test_window_waits_for_received_force_coverage(self):
        labeler = self.make_labeler()
        labeler.add_force(0.0, 0.0, now_s=0.0)
        labeler.add_force(0.1, 10.0, now_s=0.1)

        self.assertEqual(
            labeler.add_window(self.window(), now_s=0.198), []
        )

        decisions = labeler.add_force(0.2, 30.0, now_s=0.35)
        self.assertEqual(len(decisions), 1)
        self.assertTrue(decisions[0].valid)
        self.assertAlmostEqual(decisions[0].force_mean_n, 12.5)
        self.assertAlmostEqual(decisions[0].y_normalized, 0.0625)
        self.assertAlmostEqual(decisions[0].ready_at_s, 0.35)

    def test_timeout_prevents_late_force_resurrecting_window(self):
        labeler = self.make_labeler()
        labeler.add_force(0.0, 0.0, now_s=0.0)
        labeler.add_force(0.1, 10.0, now_s=0.1)
        labeler.add_window(self.window(), now_s=0.198)

        decisions = labeler.advance(0.699)
        self.assertEqual(len(decisions), 1)
        self.assertFalse(decisions[0].valid)
        self.assertEqual(decisions[0].reason, "force_wait_timeout")
        self.assertIsNone(decisions[0].force_mean_n)
        self.assertIsNone(decisions[0].y_normalized)
        self.assertEqual(
            labeler.add_force(0.2, 30.0, now_s=0.8), []
        )

        # A late arrival must enforce expiry without a timer tick.
        labeler = self.make_labeler()
        labeler.add_force(0.0, 0.0, now_s=0.0)
        labeler.add_force(0.1, 10.0, now_s=0.1)
        labeler.add_window(self.window(), now_s=0.198)

        decisions = labeler.add_force(0.2, 30.0, now_s=0.8)
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0].reason, "force_wait_timeout")

    def test_zero_invalid_force_and_force_gaps(self):
        cases = [
            (
                [0.0, 0.1, 0.2], [0.0, 0.0, 0.0],
                [True, True, True], None,
            ),
            (
                [0.0, 0.1, 0.2], [80.0, 80.0, 80.0],
                [True, False, True], "invalid_force_sample",
            ),
            (
                [0.0, 0.1, 0.2], [80.0, float("nan"), 80.0],
                [True, True, True], "invalid_force_sample",
            ),
            (
                [0.0, 0.3], [80.0, 80.0],
                [True, True], "force_gap",
            ),
        ]

        for times, values, flags, reason in cases:
            with self.subTest(reason=reason, values=values):
                labeler = self.make_labeler()

                for time_s, value, valid in zip(times, values, flags):
                    labeler.add_force(
                        time_s, value, time_s, valid=valid
                    )

                decisions = labeler.add_window(
                    self.window(), now_s=times[-1] + 0.01
                )

                self.assertEqual(len(decisions), 1)
                self.assertEqual(decisions[0].reason, reason)
                self.assertEqual(
                    decisions[0].valid, reason is None
                )

                if reason is None:
                    self.assertEqual(decisions[0].force_mean_n, 0.0)
                    self.assertEqual(decisions[0].y_normalized, 0.0)
                else:
                    self.assertIsNone(decisions[0].y_normalized)

    def test_buffer_limits_fail_visibly(self):
        labeler = self.make_labeler(max_force_samples=2)
        labeler.add_force(0.0, 80.0, now_s=0.0)
        labeler.add_force(0.1, 80.0, now_s=0.1)

        with self.assertRaises(BufferError):
            labeler.add_force(0.2, 80.0, now_s=0.2)
        with self.assertRaises(RuntimeError):
            labeler.advance(0.3)

        labeler = self.make_labeler(max_pending_windows=1)
        labeler.add_window(self.window(), now_s=0.198)

        with self.assertRaises(BufferError):
            labeler.add_window(self.window(0.1), now_s=0.298)


if __name__ == "__main__":
    unittest.main()
