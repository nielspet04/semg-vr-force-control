"""Incremental measured-force labels for completed EMG windows."""

import argparse
from collections import Counter, deque
from dataclasses import dataclass
import json
import math
from pathlib import Path

from semg_vr.processing.force_alignment import (
    ForceCoverageError, ForceSeries, normalize_force,
)
from semg_vr.processing.streaming_windows import (
    EMGWindow, EMGWindowProcessor, RATE,
)


@dataclass(frozen=True)
class LabelDecision:
    window: EMGWindow
    block_id: str | None
    split: str | None
    force_mean_n: float | None
    y_normalized: float | None
    valid: bool
    reason: str | None
    window_received_at_s: float
    ready_at_s: float


class StreamingLabeler:
    """All method times use the same session-relative arrival clock.

    Blocks and preprocessing ID must already be validated. Call advance()
    periodically when no samples arrive. Buffer overflow closes the labeler.
    """

    def __init__(
        self, blocks, preprocessing_id, zero_n, reference_n,
        max_wait_s=0.5, max_gap_s=0.2,
        max_force_samples=128, max_pending_windows=64,
    ):
        normalize_force(0.0, zero_n, reference_n)
        if not (
            math.isfinite(max_wait_s) and max_wait_s > 0
            and math.isfinite(max_gap_s) and max_gap_s > 0
        ):
            raise ValueError("Wait and gap limits must be finite and positive")
        if max_force_samples < 2 or max_pending_windows < 1:
            raise ValueError("Buffer capacities are too small")

        self.blocks = tuple(dict(block) for block in blocks)
        self.preprocessing_id = preprocessing_id
        self.zero_n = float(zero_n)
        self.reference_n = float(reference_n)
        self.max_wait_s = max_wait_s
        self.max_gap_s = max_gap_s
        self.max_force_samples = max_force_samples
        self.max_pending_windows = max_pending_windows

        self._force = deque()
        self._pending = deque()
        self._now = None
        self._last_force_time = None
        self._last_window_start = None
        self._closed = False

    def _overflow(self, message):
        self._closed = True
        raise BufferError(message)

    def _decision(self, pending, now, reason=None, mean=None):
        window, arrived, block = pending
        valid = reason is None
        return LabelDecision(
            window=window,
            block_id=None if block is None else block["block_id"],
            split=None if block is None else block["split"],
            force_mean_n=mean if valid else None,
            y_normalized=(
                normalize_force(mean, self.zero_n, self.reference_n)
                if valid else None
            ),
            valid=valid,
            reason=reason,
            window_received_at_s=arrived,
            ready_at_s=now,
        )

    def _prune(self):
        if self._last_window_start is None:
            return

        earliest = (
            self._pending[0][0].start_s
            if self._pending else self._last_window_start
        )

        # Keep the left neighbour needed for interpolation.
        while len(self._force) >= 2 and self._force[1][0] <= earliest:
            self._force.popleft()

    def _drain(self, now, final=False):
        decisions = []

        while self._pending:
            pending = self._pending[0]
            window, arrived, _ = pending
            mean = None

            if now - arrived > self.max_wait_s + 1e-12:
                reason = "force_wait_timeout"
            elif not self._force or self._force[-1][0] < window.end_s:
                if not final:
                    break
                reason = "missing_force_coverage"
            else:
                series = ForceSeries(
                    [row[0] for row in self._force],
                    [row[1] for row in self._force],
                    [row[2] for row in self._force],
                )
                try:
                    mean = series.mean_over(
                        window.start_s, window.end_s,
                        max_gap_s=self.max_gap_s,
                    )
                    reason = None
                except ForceCoverageError as error:
                    reason = str(error)

            self._pending.popleft()
            decisions.append(
                self._decision(pending, now, reason, mean)
            )

        self._prune()
        return decisions

    def advance(self, now_s):
        if self._closed:
            raise RuntimeError("Labeler is closed; start a new one")

        now = float(now_s)
        if not math.isfinite(now):
            raise ValueError("Arrival time must be finite")
        if self._now is not None and now < self._now:
            raise ValueError("Arrival clock moved backwards")

        self._now = now
        return self._drain(now)

    def add_force(self, sample_time_s, force_n, now_s, valid=True):
        timestamp = float(sample_time_s)
        value = float(force_n)

        if not math.isfinite(timestamp):
            raise ValueError("Force sample time must be finite")
        if (
            self._last_force_time is not None
            and timestamp <= self._last_force_time
        ):
            raise ValueError("Force sample times must increase")

        # Expire old windows before considering this newly arrived sample.
        decisions = self.advance(now_s)

        if len(self._force) >= self.max_force_samples:
            self._overflow("Force history overflow")

        self._force.append((timestamp, value, bool(valid)))
        self._last_force_time = timestamp
        decisions.extend(self._drain(self._now))
        return decisions

    def add_window(self, window, now_s):
        if window.preprocessing_id != self.preprocessing_id:
            raise ValueError("Incompatible window preprocessing")
        if self._last_window_start is not None:
            if window.start_s <= self._last_window_start:
                raise ValueError("Window start times must increase")

        decisions = self.advance(now_s)
        self._last_window_start = window.start_s

        matches = [
            block for block in self.blocks
            if block["start_s"] <= window.start_s
            and window.end_s <= block["end_s"]
            and block["split"] != "exclude"
        ]
        block = matches[0] if len(matches) == 1 else None
        pending = (window, self._now, block)

        if not window.valid:
            decisions.append(self._decision(
                pending, self._now, "invalid_emg_window"
            ))
        elif block is None:
            decisions.append(self._decision(
                pending, self._now, "block_boundary_or_unassigned"
            ))
        else:
            if len(self._pending) >= self.max_pending_windows:
                self._overflow("Pending window overflow")
            self._pending.append(pending)

        decisions.extend(self._drain(self._now))
        return decisions

    def finish(self):
        decisions = self.advance(
            0.0 if self._now is None else self._now
        )
        decisions.extend(self._drain(self._now, final=True))
        self._closed = True
        return decisions


def labelled_replay(session_directory, preprocessing_path, speed=0.0):
    from semg_vr.processing.dataset import load_blocks, load_preprocessing
    from semg_vr.realtime.replay import replay_session

    session = Path(session_directory)
    metadata = json.loads(
        (session / "metadata.json").read_text(encoding="utf-8")
    )

    if (
        metadata["emg_rate_hz"] != RATE
        or metadata["channel_order"] != list(range(8))
        or metadata["force_units"] != "N"
    ):
        raise ValueError(
            "Unsupported recording channels, rate or force units"
        )

    info = load_preprocessing(preprocessing_path)
    processor = EMGWindowProcessor(info["preprocessing_id"])
    labeler = StreamingLabeler(
        load_blocks(session / "events.csv"),
        info["preprocessing_id"],
        metadata["zero_n"],
        metadata["reference_n"],
    )

    for sample in replay_session(session, speed=speed):
        # Original arrival clock keeps decisions independent of replay speed.
        now = sample.recorded_receive_time_s

        if sample.stream == "force":
            if sample.units != "N" or len(sample.values) != 1:
                raise ValueError("Expected one force channel in newtons")
            yield from labeler.add_force(
                sample.sample_time_s, sample.values[0], now,
                valid=sample.valid,
            )

        elif sample.stream == "emg":
            yield from labeler.advance(now)
            window = processor.push(
                sample.sequence, sample.sample_time_s,
                sample.values, valid=sample.valid,
            )
            if window is not None:
                yield from labeler.add_window(window, now)

        else:
            raise ValueError("Unknown replay stream")

    yield from labeler.finish()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("session", type=Path)
    parser.add_argument("--preprocessing", type=Path, required=True)
    parser.add_argument("--speed", type=float, default=0.0)
    parser.add_argument("--show-labels", action="store_true")
    args = parser.parse_args()

    accepted = 0
    rejected = Counter()

    for decision in labelled_replay(
        args.session, args.preprocessing, speed=args.speed
    ):
        if decision.valid:
            accepted += 1
            if args.show_labels and accepted % 10 == 1:
                print(
                    f"[{decision.window.start_s:.1f}, "
                    f"{decision.window.end_s:.1f}) "
                    f"{decision.force_mean_n:.2f} N "
                    f"y={decision.y_normalized:.3f} "
                    f"split={decision.split}",
                    flush=True,
                )
        else:
            rejected[decision.reason] += 1

    print(f"Accepted windows: {accepted}")
    print(f"Rejections: {dict(rejected)}")


if __name__ == "__main__":
    main() 
