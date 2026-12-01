"""Force acquisition contract and a timed synthetic adapter."""

import argparse
from dataclasses import dataclass
import math
import time
from typing import Callable, Protocol

import numpy as np

from semg_vr.acquisition.dummy_session import synthetic_force_n


@dataclass(frozen=True)
class ForceSample:
    sequence: int
    sample_time_s: float
    receive_time_s: float
    force_n: float
    source: str
    valid: bool
    synthetic: bool
    timestamp_origin: str


class ForceSource(Protocol):
    def connect(self) -> None: ...
    def start(self) -> None: ...
    def read(self, timeout_s: float = 0.1) -> ForceSample | None: ...
    def stop(self) -> None: ...
    def disconnect(self) -> None: ...


class SessionClock:
    """Create one instance and share now_s with every live adapter."""

    def __init__(self):
        self._origin = time.monotonic()

    def now_s(self):
        return time.monotonic() - self._origin


class DummyForceSource:
    """Generate nominal 10 Hz samples using a shared session clock.

    Values are deterministic for a seed, regardless of polling cadence.
    Starting again begins a new recording segment; record that event.
    Keep the source running across ordinary calibration block changes.
    """

    sampling_rate_hz = 10

    def __init__(
        self, clock: Callable[[], float], *,
        scenario="constant", seed=42, noise_std_n=0.0,
        max_backlog_samples=10, sleep=time.sleep,
    ):
        synthetic_force_n(0.0, scenario)

        if not math.isfinite(noise_std_n) or noise_std_n < 0:
            raise ValueError(
                "Noise standard deviation must be nonnegative"
            )
        if (
            not isinstance(max_backlog_samples, int)
            or isinstance(max_backlog_samples, bool)
            or max_backlog_samples < 1
        ):
            raise ValueError(
                "Maximum backlog must be a positive integer"
            )

        self.clock = clock
        self.sleep = sleep
        self.scenario = scenario
        self.seed = seed
        self.noise_std_n = noise_std_n
        self.max_backlog_samples = max_backlog_samples
        self.started_at_s = None

        self._last_clock = None
        self._connected = False
        self._running = False
        self._sequence = 0
        self._rng = None

    def configuration(self):
        return {
            "source": "dummy",
            "synthetic": True,
            "scenario": self.scenario,
            "seed": self.seed,
            "noise_std_n": self.noise_std_n,
            "sampling_rate_hz": self.sampling_rate_hz,
            "force_units": "N",
            "timestamp_domain": "session_relative_seconds",
            "timestamp_origin": "synthetic_nominal",
            "started_at_s": self.started_at_s,
            "max_backlog_samples": self.max_backlog_samples,
        }

    def _now(self):
        now = float(self.clock())
        if (
            not math.isfinite(now)
            or now < 0
            or (
                self._last_clock is not None
                and now < self._last_clock
            )
        ):
            self._running = False
            raise ValueError(
                "Session clock must be finite and monotonic"
            )

        self._last_clock = now
        return now

    def connect(self):
        if self._connected:
            raise RuntimeError("Force source is already connected")
        self._connected = True

    def start(self):
        if not self._connected:
            raise RuntimeError(
                "Connect the force source before starting"
            )
        if self._running:
            raise RuntimeError("Force source is already running")

        self.started_at_s = self._now()
        self._rng = np.random.default_rng(self.seed)
        self._sequence = 0
        self._running = True

    def read(self, timeout_s=0.1):
        if not self._running:
            raise RuntimeError("Force source is not running")

        timeout_s = float(timeout_s)
        if not math.isfinite(timeout_s) or timeout_s < 0:
            raise ValueError(
                "Read timeout must be finite and nonnegative"
            )

        now = self._now()
        deadline = now + timeout_s
        elapsed_sample_s = self._sequence / self.sampling_rate_hz
        scheduled = self.started_at_s + elapsed_sample_s

        while now < scheduled and now < deadline:
            self.sleep(min(scheduled, deadline) - now)
            now = self._now()

        if now < scheduled:
            return None

        backlog = (
            math.floor(
                (now - scheduled) * self.sampling_rate_hz + 1e-9
            ) + 1
        )
        if backlog > self.max_backlog_samples:
            self._running = False
            raise BufferError(
                f"Dummy force backlog {backlog} exceeds "
                f"limit {self.max_backlog_samples}"
            )

        value = float(synthetic_force_n(
            elapsed_sample_s, self.scenario
        ))
        value += float(self._rng.normal(0.0, self.noise_std_n))

        sample = ForceSample(
            sequence=self._sequence,
            sample_time_s=scheduled,
            receive_time_s=now,
            force_n=value,
            source="dummy",
            valid=math.isfinite(value),
            synthetic=True,
            timestamp_origin="synthetic_nominal",
        )
        self._sequence += 1
        return sample

    def stop(self):
        self._running = False

    def disconnect(self):
        self.stop()
        self._connected = False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument(
        "--scenario",
        choices=["constant", "ramps"],
        default="constant",
    )
    args = parser.parse_args()

    if args.samples < 1:
        parser.error("--samples must be positive")

    clock = SessionClock()
    source: ForceSource = DummyForceSource(
        clock.now_s, scenario=args.scenario
    )
    source.connect()
    count = 0

    try:
        source.start()
        print("sequence sample_s receive_s force_N valid")

        while count < args.samples:
            sample = source.read(timeout_s=0.1)
            if sample is None:
                continue

            count += 1
            print(
                f"{sample.sequence:8d} "
                f"{sample.sample_time_s:8.4f} "
                f"{sample.receive_time_s:9.4f} "
                f"{sample.force_n:7.2f} {sample.valid}",
                flush=True,
            )
    finally:
        source.stop()
        source.disconnect()

    print(f"Collected force samples: {count}")


if __name__ == "__main__":
    main()
