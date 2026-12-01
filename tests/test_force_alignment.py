"""Analytical checks for measured-force alignment."""

import unittest

from semg_vr.processing.force_alignment import (
    ForceCoverageError,
    ForceSeries,
    normalize_force,
)


class ForceAlignmentTests(unittest.TestCase):
    def test_constant_force(self):
        series = ForceSeries(
            [0.0, 0.1, 0.2],
            [80.0, 80.0, 80.0],
        )
        self.assertAlmostEqual(
            series.mean_over(0.0, 0.2), 80.0
        )

    def test_time_weighted_mean(self):
        series = ForceSeries(
            [0.0, 0.1, 0.2],
            [0.0, 10.0, 30.0],
        )
        self.assertAlmostEqual(
            series.mean_over(0.0, 0.2), 12.5
        )

    def test_interpolated_window_boundaries(self):
        series = ForceSeries(
            [0.0, 0.1, 0.2],
            [0.0, 10.0, 30.0],
        )
        self.assertAlmostEqual(
            series.mean_over(0.025, 0.175), 11.875
        )

    def test_linear_ramp_with_irregular_sample_times(self):
        # F(t) = 100*t. Its mean over [0.02, 0.18) is 10 N.
        series = ForceSeries(
            [0.0, 0.03, 0.11, 0.2],
            [0.0, 3.0, 11.0, 20.0],
        )
        self.assertAlmostEqual(
            series.mean_over(0.02, 0.18), 10.0
        )

    def test_missing_coverage_is_rejected(self):
        series = ForceSeries(
            [0.0, 0.1, 0.2],
            [80.0, 80.0, 80.0],
        )

        for start, end in [(-0.1, 0.1), (0.1, 0.3)]:
            with self.subTest(start=start, end=end):
                with self.assertRaisesRegex(
                    ForceCoverageError,
                    "missing_force_coverage",
                ):
                    series.mean_over(start, end)

    def test_gap_greater_than_200_ms_is_rejected(self):
        series = ForceSeries(
            [0.0, 0.1, 0.4, 0.5],
            [80.0, 80.0, 80.0, 80.0],
        )
        with self.assertRaisesRegex(
            ForceCoverageError, "force_gap"
        ):
            series.mean_over(0.15, 0.35)

    def test_gap_of_exactly_200_ms_is_allowed(self):
        series = ForceSeries([0.0, 0.2], [0.0, 20.0])
        self.assertAlmostEqual(
            series.mean_over(0.0, 0.2), 10.0
        )

    def test_invalid_or_nonfinite_force_is_rejected(self):
        cases = [
            ([80.0, 80.0, 80.0], [True, False, True]),
            ([80.0, float("nan"), 80.0], None),
        ]

        for values, valid in cases:
            with self.subTest(values=values, valid=valid):
                series = ForceSeries(
                    [0.0, 0.1, 0.2], values, valid
                )
                with self.assertRaisesRegex(
                    ForceCoverageError,
                    "invalid_force_sample",
                ):
                    series.mean_over(0.0, 0.2)

    def test_invalid_samples_outside_support_do_not_reject(self):
        series = ForceSeries(
            [0.0, 0.1, 0.2, 0.3],
            [float("nan"), 80.0, 80.0, float("nan")],
            [False, True, True, False],
        )
        self.assertAlmostEqual(
            series.mean_over(0.1, 0.2), 80.0
        )

    def test_valid_zero_force(self):
        series = ForceSeries(
            [0.0, 0.1, 0.2],
            [0.0, 0.0, 0.0],
        )
        self.assertEqual(series.mean_over(0.0, 0.2), 0.0)

    def test_unordered_timestamps_are_rejected(self):
        with self.assertRaises(ValueError):
            ForceSeries(
                [0.0, 0.2, 0.1],
                [0.0, 20.0, 10.0],
            )

    def test_normalization(self):
        self.assertAlmostEqual(
            normalize_force(80.0, 0.0, 200.0), 0.4
        )
        self.assertAlmostEqual(
            normalize_force(90.0, 10.0, 200.0), 0.4
        )
        self.assertEqual(
            normalize_force(5.0, 10.0, 200.0), 0.0
        )
        self.assertAlmostEqual(
            normalize_force(250.0, 0.0, 200.0), 1.25
        )

    def test_invalid_reference_is_rejected(self):
        for reference in [0.0, -1.0, float("nan")]:
            with self.subTest(reference=reference):
                with self.assertRaises(ValueError):
                    normalize_force(80.0, 0.0, reference)


if __name__ == "__main__":
    unittest.main()
