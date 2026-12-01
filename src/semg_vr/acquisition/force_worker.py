"""Read a force source independently of downstream processing."""

import argparse
import math
from queue import Empty, Full, Queue
import sys
from threading import Event, Lock, Thread
import time

from semg_vr.acquisition.force_sources import (
    DummyForceSource, ForceSample, ForceSource, SessionClock,
)


class AcquisitionError(RuntimeError):
    """Acquisition failed; the affected recording block is invalid."""


class ForceAcquisitionWorker:
    """Single-use worker with one FIFO consumer.

    The worker owns connect/start/read/stop/disconnect. Source read()
    must honour its timeout so shutdown can finish.
    """

    def __init__(
        self, source: ForceSource, *,
        queue_capacity=128, read_timeout_s=0.1, sample_limit=None,
    ):
        if (
            isinstance(queue_capacity, bool)
            or not isinstance(queue_capacity, int)
            or queue_capacity < 1
        ):
            raise ValueError("queue_capacity must be a positive integer")

        if (
            sample_limit is not None
            and (
                isinstance(sample_limit, bool)
                or not isinstance(sample_limit, int)
                or sample_limit < 1
            )
        ):
            raise ValueError(
                "sample_limit must be a positive integer or None"
            )

        if not math.isfinite(read_timeout_s) or read_timeout_s <= 0:
            raise ValueError("Read timeout must be finite and positive")

        self.source = source
        self.read_timeout_s = read_timeout_s
        self.sample_limit = sample_limit
        self._queue = Queue(maxsize=queue_capacity)
        self._stop = Event()
        self._ready = Event()
        self._done = Event()
        self._lock = Lock()
        self._thread = None
        self._errors = []
        self._read_count = 0
        self._queued_count = 0
        self._delivered_count = 0

    @property
    def errors(self):
        with self._lock:
            return tuple(self._errors)

    @property
    def stats(self):
        with self._lock:
            result = {
                "read": self._read_count,
                "queued": self._queued_count,
                "delivered": self._delivered_count,
                "failed": bool(self._errors),
            }
        result["queued_remaining"] = self._queue.qsize()
        result["finished"] = self._done.is_set()
        return result

    def _record_error(self, error):
        with self._lock:
            self._errors.append(error)

    def _raise_if_failed(self):
        errors = self.errors
        if errors:
            raise AcquisitionError(
                "Force acquisition failed; invalidate the affected block"
            ) from errors[0]

    def _run(self):
        try:
            self.source.connect()
            if self._stop.is_set():
                return

            self.source.start()
            self._ready.set()
            produced = 0

            while not self._stop.is_set():
                if (
                    self.sample_limit is not None
                    and produced >= self.sample_limit
                ):
                    break

                sample = self.source.read(
                    timeout_s=self.read_timeout_s
                )
                if sample is None:
                    continue
                if not isinstance(sample, ForceSample):
                    raise TypeError(
                        "Source must return ForceSample or None"
                    )

                with self._lock:
                    self._read_count += 1

                try:
                    self._queue.put_nowait(sample)
                except Full as error:
                    raise BufferError(
                        "Force acquisition queue overflow"
                    ) from error

                produced += 1
                with self._lock:
                    self._queued_count += 1

        except BaseException as error:
            self._record_error(error)

        finally:
            self._ready.set()
            for cleanup in (
                self.source.stop, self.source.disconnect
            ):
                try:
                    cleanup()
                except BaseException as error:
                    self._record_error(error)
            self._done.set()

    def start(self, timeout_s=5.0):
        if not math.isfinite(timeout_s) or timeout_s <= 0:
            raise ValueError(
                "Startup timeout must be finite and positive"
            )
        if self._thread is not None:
            raise RuntimeError(
                "Create a new worker for another acquisition"
            )

        self._thread = Thread(
            target=self._run,
            name="force-acquisition",
            daemon=True,
        )
        self._thread.start()

        if not self._ready.wait(timeout_s):
            self._stop.set()
            error = TimeoutError(
                "Force source startup did not finish in time"
            )
            self._record_error(error)
            raise error

        self._raise_if_failed()

    def get(self, timeout_s=0.25):
        if self._thread is None:
            raise RuntimeError(
                "Start the acquisition worker first"
            )
        if not math.isfinite(timeout_s) or timeout_s < 0:
            raise ValueError(
                "Get timeout must be finite and nonnegative"
            )

        deadline = time.monotonic() + timeout_s

        while True:
            self._raise_if_failed()

            if self._done.is_set() and self._queue.empty():
                raise StopIteration

            remaining = max(
                0.0, deadline - time.monotonic()
            )
            try:
                sample = self._queue.get(
                    timeout=min(remaining, 0.05)
                )
            except Empty:
                self._raise_if_failed()

                # Recheck the queue at the top: a final sample may
                # have arrived just as this wait timed out.
                if self._done.is_set():
                    continue

                if time.monotonic() >= deadline:
                    raise TimeoutError(
                        "No force sample available before timeout"
                    )
                continue

            self._raise_if_failed()
            with self._lock:
                self._delivered_count += 1
            return sample

    def stop(self, timeout_s=2.0, raise_on_error=True):
        if not math.isfinite(timeout_s) or timeout_s < 0:
            raise ValueError(
                "Shutdown timeout must be finite and nonnegative"
            )
        if self._thread is None:
            return

        self._stop.set()
        self._thread.join(timeout_s)

        if self._thread.is_alive():
            raise TimeoutError(
                "Force source did not stop; worker is still active"
            )
        if raise_on_error:
            self._raise_if_failed()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument(
        "--consumer-delay", type=float, default=0.15
    )
    parser.add_argument(
        "--queue-capacity", type=int, default=128
    )
    args = parser.parse_args()

    if (
        not math.isfinite(args.consumer_delay)
        or args.consumer_delay < 0
    ):
        parser.error(
            "--consumer-delay must be finite and nonnegative"
        )

    clock = SessionClock()
    worker = ForceAcquisitionWorker(
        DummyForceSource(clock.now_s),
        queue_capacity=args.queue_capacity,
        sample_limit=args.samples,
    )

    try:
        worker.start()

        while True:
            try:
                sample = worker.get(timeout_s=0.25)
            except TimeoutError:
                continue
            except StopIteration:
                break

            print(
                f"seq={sample.sequence:03d} "
                f"sample={sample.sample_time_s:.3f}s "
                f"received={sample.receive_time_s:.3f}s "
                f"consumed={clock.now_s():.3f}s "
                f"force={sample.force_n:.2f} N",
                flush=True,
            )
            time.sleep(args.consumer_delay)

    finally:
        worker.stop(
            raise_on_error=sys.exc_info()[0] is None
        )

    print(worker.stats)


if __name__ == "__main__":
    main()
