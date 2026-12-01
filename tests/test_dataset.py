"""Integration checks using temporary synthetic recordings."""

from contextlib import redirect_stdout
import csv
from io import StringIO
from pathlib import Path
import tempfile
import unittest

import numpy as np

from semg_vr.acquisition.dummy_session import record_dummy_session
from semg_vr.processing.dataset import build_dataset

ROOT = Path(__file__).resolve().parents[1]
PREPROCESSING = ROOT / "tests/fixtures/baseline_preprocessing/metadata.json"


class DatasetTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.session = Path(temporary.name) / "dummy"
        with redirect_stdout(StringIO()):
            record_dummy_session(self.session)

    def test_constant_fixture_and_repeatability(self):
        first, report = build_dataset(self.session, PREPROCESSING)
        self.assertEqual(first["X"].shape, (198, 8, 100, 1))
        self.assertEqual(first["X"].dtype, np.dtype("float32"))
        self.assertTrue(np.isfinite(first["X"]).all())
        self.assertTrue(first["valid"].all())
        self.assertEqual(report["accepted_windows"], 198)
        self.assertEqual(
            report["rejection_counts"], {"missing_force_coverage": 1}
        )
        np.testing.assert_allclose(first["force_mean_n"], 80.0)
        np.testing.assert_allclose(first["y_normalized"], 0.4)
        self.assertAlmostEqual(first["window_start_s"][0], 10.0)
        self.assertAlmostEqual(first["window_end_s"][-1], 29.9)
        second, _ = build_dataset(self.session, PREPROCESSING)
        for key in first:
            np.testing.assert_array_equal(first[key], second[key])

    def test_block_split_isolation_and_target_independence(self):
        with (self.session / "events.csv").open(
            "w", newline="", encoding="utf-8"
        ) as stream:
            writer = csv.writer(stream)
            writer.writerow([
                "block_id", "phase", "start_s", "end_s",
                "target_normalized", "split",
            ])
            writer.writerow(["train", "hold", 10, 20, 0.9, "train"])
            writer.writerow([
                "validation", "hold", 20, 30, 0.9, "validation"
            ])
        arrays, report = build_dataset(self.session, PREPROCESSING)
        self.assertEqual(report["accepted_windows"], 197)
        self.assertEqual(
            report["rejection_counts"],
            {"block_boundary_or_unassigned": 1, "missing_force_coverage": 1},
        )
        train = arrays["split"] == "train"
        validation = arrays["split"] == "validation"
        self.assertTrue(train.any() and validation.any())
        self.assertTrue(np.all(arrays["window_end_s"][train] <= 20))
        self.assertTrue(np.all(arrays["window_start_s"][validation] >= 20))
        np.testing.assert_allclose(arrays["y_normalized"], 0.4)

    def test_emg_discontinuity_is_rejected(self):
        path = self.session / "emg/chunk_00000.npz"
        with np.load(path, allow_pickle=False) as chunk:
            data = {key: chunk[key].copy() for key in chunk.files}
        data["sequence"][100] += 1
        np.savez_compressed(path, **data)
        with self.assertRaisesRegex(ValueError, "continuous"):
            build_dataset(self.session, PREPROCESSING)


if __name__ == "__main__":
    unittest.main()
