"""Measured-force labels for session-relative time intervals."""

from bisect import bisect_left, bisect_right
import math
from typing import Sequence


class ForceCoverageError(ValueError):
    """The requested interval cannot receive a valid force label."""


class ForceSeries:
    """Force samples in strictly increasing session-relative seconds.

    Values remain in newtons. Invalid or non-finite force readings are
    permitted in the series, but intervals requiring them are rejected.
    """

    def __init__(
        self,
        times_s: Sequence[float],
        values_n: Sequence[float],
        valid: Sequence[bool] | None = None,
    ):
        self.times = tuple(float(t) for t in times_s)
        self.values = tuple(float(value) for value in values_n)

        if len(self.times) != len(self.values):
            raise ValueError("Force timestamps and values differ in length")

        if valid is None:
            self.valid = (True,) * len(self.times)
        else:
            self.valid = tuple(bool(flag) for flag in valid)

        if len(self.valid) != len(self.times):
            raise ValueError("Force validity flags differ in length")

        if not all(math.isfinite(t) for t in self.times):
            raise ValueError("Force timestamps must be finite")

        if any(
            following <= previous
            for previous, following in zip(
                self.times, self.times[1:]
            )
        ):
            raise ValueError(
                "Force timestamps must be strictly increasing"
            )

    def _interpolate(self, time_s: float) -> float:
        """Interpolate within previously checked valid coverage."""
        index = bisect_right(self.times, time_s) - 1

        if (
            time_s == self.times[index]
            or index == len(self.times) - 1
        ):
            return self.values[index]

        left_time = self.times[index]
        right_time = self.times[index + 1]
        fraction = (
            (time_s - left_time) / (right_time - left_time)
        )

        return (
            self.values[index]
            + fraction
            * (self.values[index + 1] - self.values[index])
        )

    def mean_over(
        self,
        start_s: float,
        end_s: float,
        max_gap_s: float = 0.2,
    ) -> float:
        """Return the time-weighted mean over [start_s, end_s).

        Linear interpolation requires valid neighbouring samples.
        Missing coverage, invalid samples and excessive gaps raise
        ForceCoverageError instead of producing a replacement label.
        """
        start_s = float(start_s)
        end_s = float(end_s)
        max_gap_s = float(max_gap_s)

        if not (
            math.isfinite(start_s)
            and math.isfinite(end_s)
            and start_s < end_s
        ):
            raise ValueError("Window must have finite start < end")

        if not math.isfinite(max_gap_s) or max_gap_s <= 0:
            raise ValueError("Maximum force gap must be positive")

        if (
            len(self.times) < 2
            or start_s < self.times[0]
            or end_s > self.times[-1]
        ):
            raise ForceCoverageError("missing_force_coverage")

        # Include the force samples needed to interpolate both ends.
        left = bisect_right(self.times, start_s) - 1
        right = bisect_left(self.times, end_s)

        for index in range(left, right + 1):
            if (
                not self.valid[index]
                or not math.isfinite(self.values[index])
            ):
                raise ForceCoverageError("invalid_force_sample")

        for index in range(left, right):
            gap = self.times[index + 1] - self.times[index]
            # Allow negligible floating-point rounding at 200 ms.
            if gap > max_gap_s + 1e-12:
                raise ForceCoverageError("force_gap")

        knots = [start_s]
        knots.extend(
            time_s
            for time_s in self.times[left:right + 1]
            if start_s < time_s < end_s
        )
        knots.append(end_s)

        values = [self._interpolate(t) for t in knots]

        area = math.fsum(
            0.5 * (left_value + right_value)
            * (right_time - left_time)
            for left_time, right_time, left_value, right_value
            in zip(
                knots,
                knots[1:],
                values,
                values[1:],
            )
        )

        return area / (end_s - start_s)


def normalize_force(
    mean_force_n: float,
    zero_n: float,
    reference_n: float,
) -> float:
    """Normalize using a fixed, already zero-corrected reference."""
    mean_force_n = float(mean_force_n)
    zero_n = float(zero_n)
    reference_n = float(reference_n)

    if not all(
        math.isfinite(value)
        for value in (mean_force_n, zero_n, reference_n)
    ):
        raise ValueError("Force normalization inputs must be finite")

    if reference_n <= 0:
        raise ValueError("Force reference must be positive")

    return max(0.0, mean_force_n - zero_n) / reference_n
