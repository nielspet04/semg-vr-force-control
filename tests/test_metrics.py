import math
import unittest

from semg_vr.analysis.metrics import tracking_metrics


class TrackingMetricsTests(unittest.TestCase):
    def test_known_errors_and_inclusive_tolerance(self):
        result = tracking_metrics([10, 10, 10], [9, 10, 12], tolerance_n=1)
        self.assertEqual(result["n_samples"], 3)
        self.assertEqual(result["mae_n"], 1)
        self.assertAlmostEqual(result["rmse_n"], math.sqrt(5 / 3))
        self.assertAlmostEqual(result["bias_n"], 1 / 3)
        self.assertAlmostEqual(result["fraction_within_tolerance"], 2 / 3)

    def test_perfect_tracking(self):
        result = tracking_metrics([0, 2], [0, 2], tolerance_n=0)
        self.assertEqual(result["rmse_n"], 0)
        self.assertEqual(result["fraction_within_tolerance"], 1)

    def test_invalid_inputs(self):
        cases = [([], [], 1), ([1], [1, 2], 1), ([math.nan], [1], 1),
                 ([1], [math.inf], 1), ([1], [1], -1), ([1], [1], math.nan)]
        for target, measured, tolerance in cases:
            with self.subTest(target=target, measured=measured, tolerance=tolerance):
                with self.assertRaises(ValueError):
                    tracking_metrics(target, measured, tolerance_n=tolerance)
