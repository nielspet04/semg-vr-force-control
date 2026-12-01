"""Threaded acquisition: independence, FIFO delivery, faults and shutdown."""

from queue import Empty
from threading import Event, get_ident
import unittest
from unittest.mock import patch

from semg_vr.acquisition.force_sources import ForceSample
from semg_vr.acquisition.force_worker import (
    AcquisitionError, ForceAcquisitionWorker,
)


class FastSource:
    def __init__(self, fail_at=None):
        self.fail_at = fail_at
        self.calls = []
        self.sequence = 0
        self.disconnected = Event()

    def _call(self, name):
        self.calls.append((name, get_ident()))
        if self.fail_at == name:
            raise OSError(f"Injected {name} failure")

    def connect(self):
        self._call("connect")

    def start(self):
        self._call("start")

    def read(self, timeout_s=0.1):
        self._call("read")
        sequence = self.sequence
        self.sequence += 1
        return ForceSample(
            sequence=sequence,
            sample_time_s=sequence / 10,
            receive_time_s=sequence / 10,
            force_n=80.0,
            source="dummy",
            valid=True,
            synthetic=True,
            timestamp_origin="synthetic_nominal",
        )

    def stop(self):
        self._call("stop")

    def disconnect(self):
        self._call("disconnect")
        self.disconnected.set()


class GatedSource(FastSource):
    def __init__(self):
        super().__init__()
        self.release = Event()

    def read(self, timeout_s=0.1):
        if not self.release.wait(timeout_s):
            return None
        return super().read(timeout_s)


class ForceWorkerTests(unittest.TestCase):
    def worker(self, source, **kwargs):
        worker = ForceAcquisitionWorker(
            source, read_timeout_s=0.02, **kwargs
        )
        self.addCleanup(
            lambda: worker.stop(raise_on_error=False)
        )
        return worker

    def start_allowing_immediate_failure(self, worker):
        try:
            worker.start()
        except AcquisitionError:
            pass

    def test_acquisition_finishes_before_consumer_and_queue_drains(self):
        source = FastSource()
        worker = self.worker(
            source, queue_capacity=8, sample_limit=5
        )
        worker.start()
        self.assertTrue(source.disconnected.wait(1.0))
        worker.stop()

        self.assertEqual(worker.stats["queued"], 5)
        self.assertEqual(worker.stats["delivered"], 0)

        samples = [worker.get(0) for _ in range(5)]
        self.assertEqual(
            [sample.sequence for sample in samples],
            list(range(5)),
        )
        with self.assertRaises(StopIteration):
            worker.get(0)

        self.assertEqual(worker.stats["delivered"], 5)
        self.assertEqual(
            worker.stats["queued_remaining"], 0
        )

        thread_ids = {
            thread_id for _, thread_id in source.calls
        }
        self.assertEqual(len(thread_ids), 1)
        self.assertNotIn(get_ident(), thread_ids)
        self.assertEqual(
            [name for name, _ in source.calls][-2:],
            ["stop", "disconnect"],
        )

    def test_overflow_is_visible_and_stops_source(self):
        source = FastSource()
        worker = self.worker(
            source, queue_capacity=2, sample_limit=5
        )
        self.start_allowing_immediate_failure(worker)
        self.assertTrue(source.disconnected.wait(1.0))

        with self.assertRaises(AcquisitionError) as caught:
            worker.get(0)
        self.assertIsInstance(
            caught.exception.__cause__, BufferError
        )

        worker.stop(raise_on_error=False)
        self.assertTrue(worker.stats["failed"])
        self.assertEqual(worker.stats["read"], 3)
        self.assertEqual(worker.stats["queued"], 2)

        with self.assertRaises(AcquisitionError):
            worker.stop()

    def test_source_failures_propagate_and_cleanup_runs(self):
        for phase in ("connect", "start", "read"):
            with self.subTest(phase=phase):
                source = FastSource(fail_at=phase)
                worker = self.worker(
                    source, sample_limit=1
                )
                self.start_allowing_immediate_failure(worker)
                self.assertTrue(
                    source.disconnected.wait(1.0)
                )

                with self.assertRaises(AcquisitionError) as caught:
                    worker.get(0)
                self.assertIsInstance(
                    caught.exception.__cause__, OSError
                )

                worker.stop(raise_on_error=False)
                self.assertEqual(
                    [name for name, _ in source.calls][-2:],
                    ["stop", "disconnect"],
                )

    def test_timeout_is_distinct_from_end_of_stream(self):
        source = GatedSource()
        worker = self.worker(source, sample_limit=1)
        worker.start()

        with self.assertRaises(TimeoutError):
            worker.get(0.01)

        source.release.set()
        self.assertEqual(worker.get(1.0).sequence, 0)
        worker.stop()

        with self.assertRaises(StopIteration):
            worker.get(0)

    def test_final_sample_survives_consumer_timeout_race(self):
        source = GatedSource()
        worker = self.worker(source, sample_limit=1)
        worker.start()
        original_get = worker._queue.get
        injected = False

        def race(*args, **kwargs):
            nonlocal injected
            if not injected:
                injected = True
                source.release.set()
                if not source.disconnected.wait(1.0):
                    self.fail("Producer did not finish")
                worker.stop()
                # Simulate get() timing out just before
                # the final enqueue.
                raise Empty
            return original_get(*args, **kwargs)

        with patch.object(
            worker._queue, "get", side_effect=race
        ):
            self.assertEqual(
                worker.get(1.0).sequence, 0
            )

        with self.assertRaises(StopIteration):
            worker.get(0)
        self.assertEqual(worker.stats["delivered"], 1)

    def test_stop_while_waiting_cleans_up(self):
        source = GatedSource()
        worker = self.worker(source)
        worker.start()
        worker.stop(timeout_s=1.0)

        self.assertTrue(source.disconnected.is_set())
        self.assertFalse(worker.stats["failed"])
        self.assertEqual(worker.stats["read"], 0)

        with self.assertRaises(StopIteration):
            worker.get(0)


if __name__ == "__main__":
    unittest.main()
