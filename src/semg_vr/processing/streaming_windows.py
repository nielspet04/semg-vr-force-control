"""Stateful sample-by-sample EMG filtering and window construction."""

from collections import deque
from dataclasses import dataclass
from numbers import Integral

import numpy as np

from semg_vr.processing.baseline_biquad import make_baseline_filters

RATE = 500
WINDOW = 100
HOP = 50
WARMUP = 5000


@dataclass(frozen=True)
class EMGWindow:
    tensor: np.ndarray
    start_s: float
    end_s: float
    start_sequence: int
    end_sequence_exclusive: int
    preprocessing_id: str
    valid: bool = True


class EMGWindowProcessor:
    """Use a preprocessing ID already checked by load_preprocessing.

    A discontinuity blocks processing until reset() is called.
    The caller must record resets and identify interrupted blocks.
    """

    def __init__(self, preprocessing_id):
        if not isinstance(preprocessing_id, str) or not preprocessing_id:
            raise ValueError("A validated preprocessing ID is required")
        self.preprocessing_id = preprocessing_id
        self.reset()

    def reset(self):
        self._filters = make_baseline_filters()
        self._buffer = deque(maxlen=WINDOW)
        self._count = 0
        self._origin = None
        self._first_sequence = None
        self._blocked = False

    def _fail(self, message):
        self._blocked = True
        raise ValueError(message + "; call reset() before continuing")

    def push(self, sequence, sample_time_s, values, valid=True):
        if self._blocked:
            raise RuntimeError("EMG processor requires an explicit reset")

        if isinstance(sequence, bool) or not isinstance(sequence, Integral):
            self._fail("EMG sequence must be an integer")

        timestamp = float(sample_time_s)
        sample = np.asarray(values, dtype=np.float64)
        if (
            not valid
            or sample.shape != (8,)
            or not np.isfinite(sample).all()
            or not np.isfinite(timestamp)
        ):
            self._fail("Invalid EMG sample")

        if self._origin is None:
            self._origin = timestamp
            self._first_sequence = int(sequence)

        if int(sequence) != self._first_sequence + self._count:
            self._fail("EMG sequence must be continuous")

        expected_time = self._origin + self._count / RATE
        if abs(timestamp - expected_time) > 1e-9:
            self._fail("EMG timestamps must be continuous at 500 Hz")

        filtered = np.empty(8, dtype=np.float64)
        for channel in range(8):
            value = float(sample[channel])
            for filter_ in self._filters:
                value = filter_.process(value, channel)
            filtered[channel] = value

        self._buffer.append(filtered)
        self._count += 1

        if (
            self._count < WARMUP + WINDOW
            or (self._count - WARMUP - WINDOW) % HOP != 0
        ):
            return None

        tensor = np.stack(tuple(self._buffer), axis=1)[:, :, None]
        tensor = tensor.astype(np.float32)
        if not np.isfinite(tensor).all():
            self._fail("Non-finite filtered CNN input")

        start = self._count - WINDOW
        return EMGWindow(
            tensor=tensor,
            start_s=self._origin + start / RATE,
            end_s=self._origin + self._count / RATE,
            start_sequence=self._first_sequence + start,
            end_sequence_exclusive=self._first_sequence + self._count,
            preprocessing_id=self.preprocessing_id,
        )
