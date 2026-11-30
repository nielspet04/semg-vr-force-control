"""Force-tracking metrics for uniformly spaced, already aligned samples."""

import math
from collections.abc import Iterable


def tracking_metrics(
    target_n: Iterable[float],
    measured_n: Iterable[float],
    *,
    tolerance_n: float,
) -> dict[str, float | int]:
    """Return MAE, RMSE, signed bias, and fraction within an inclusive band.

    Inputs must be finite and in Newtons. The fraction is sample-weighted;
    it represents a time fraction only for uniformly spaced samples. This
    function does not align signals or remove missing/invalid observations.
    """
    target = list(target_n)
    measured = list(measured_n)
    if not target or len(target) != len(measured):
        raise ValueError("Signals must be nonempty and have equal length")
    if not math.isfinite(tolerance_n) or tolerance_n < 0:
        raise ValueError("tolerance_n must be finite and nonnegative")
    if any(not math.isfinite(v) for v in target + measured):
        raise ValueError("Signals must contain only finite numbers")
    errors = [observed - desired for desired, observed in zip(target, measured)]
    count = len(errors)
    return {
        "n_samples": count,
        "mae_n": math.fsum(abs(e) for e in errors) / count,
        "rmse_n": math.sqrt(math.fsum(e * e for e in errors) / count),
        "bias_n": math.fsum(errors) / count,
        "fraction_within_tolerance": sum(abs(e) <= tolerance_n for e in errors) / count,
    }
