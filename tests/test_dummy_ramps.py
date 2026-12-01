"""Check ramp recordings against analytical force integrals."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

import numpy as np

from semg_vr.acquisition.dummy_session import (
    record_dummy_session, synthetic_force_n,
)
from semg_vr.processing.dataset import build_dataset

ROOT = Path(__file__).resolve().parents[1]
PREPROCESSING = ROOT / "tests/fixtures/baseline_preprocessing/metadata.json"


class DummyRampTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        session = Path(temporary.name) / "ramps"
        with redirect_stdout(StringIO()):
            record_dummy_session(session, scenario="ramps")
        cls.arrays, cls.report = build_dataset(session, PREPROCESSING)

    def test_force_profile_keypoints(self):
        times = [0, 9.9, 10, 12.5, 15, 17.5, 20, 22.5, 25, 27.5, 29.9, 30]
        expected = [0, 0, 0, 80, 160, 80, 0, 80, 160, 80, 3.2, 0]
        np.testing.assert_allclose(
            synthetic_force_n(times, "ramps"), expected,
            rtol=0, atol=1e-10,
        )

    def test_split_counts_and_rejections(self):
        arrays = self.arrays
        self.assertEqual(arrays["X"].shape, (197, 8, 100, 1))
        self.assertEqual(np.count_nonzero(arrays["split"] == "train"), 99)
        self.assertEqual(
            np.count_nonzero(arrays["split"] == "validation"), 98
        )
        self.assertEqual(
            self.report["rejection_counts"],
            {"block_boundary_or_unassigned": 1, "missing_force_coverage": 1},
        )
        train = arrays["split"] == "train"
        validation = arrays["split"] == "validation"
        self.assertTrue(np.all(arrays["window_end_s"][train] <= 20))
        self.assertTrue(np.all(arrays["window_start_s"][validation] >= 20))

    def test_labels_match_analytical_integrals(self):
        arrays = self.arrays
        starts = arrays["window_start_s"]
        ends = arrays["window_end_s"]
        origins = np.where(starts < 20.0, 10.0, 20.0)

        # Integral from the start of one triangular-force block:
        # F(x)=32*x for x<=5, otherwise F(x)=32*(10-x).
        def primitive(x):
            return np.where(
                x <= 5.0, 16.0 * x**2,
                800.0 - 16.0 * (10.0 - x)**2,
            )

        expected = (
            primitive(ends - origins) - primitive(starts - origins)
        ) / (ends - starts)
        np.testing.assert_allclose(
            arrays["force_mean_n"], expected, rtol=1e-12, atol=1e-9
        )
        np.testing.assert_allclose(
            arrays["y_normalized"], expected / 200.0,
            rtol=1e-12, atol=1e-9,
        )
        self.assertAlmostEqual(arrays["force_mean_n"][0], 3.2)
        self.assertAlmostEqual(arrays["force_mean_n"].max(), 158.4)


if __name__ == "__main__":
    unittest.main()
