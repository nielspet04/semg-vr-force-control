"""Check source lifecycle, timing, deterministic values and overflow."""

import unittest

import numpy as np

from semg_vr.acquisition.force_sources import DummyForceSource


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class ForceSourceTests(unittest.TestCase):
    def make_source(self, clock, **kwargs):
        return DummyForceSource(
            clock.clock, sleep=clock.sleep, **kwargs
        )

    def test_connection_lifecycle(self):
        fake = FakeClock()
        source = self.make_source(fake)
        self.addCleanup(source.disconnect)

        with self.assertRaises(RuntimeError):
            source.start()
        with self.assertRaises(RuntimeError):
            source.read()

        source.connect()
        source.start()
        sample = source.read(timeout_s=0)

        self.assertEqual(sample.sequence, 0)
        self.assertEqual(sample.sample_time_s, 0.0)
        self.assertEqual(sample.force_n, 80.0)
        self.assertEqual(sample.source, "dummy")
        self.assertTrue(sample.valid)
        self.assertTrue(sample.synthetic)
        self.assertEqual(
            sample.timestamp_origin, "synthetic_nominal"
        )

        with self.assertRaises(RuntimeError):
            source.start()

        source.stop()
        with self.assertRaises(RuntimeError):
            source.read()

        source.disconnect()
        with self.assertRaises(RuntimeError):
            source.start()

    def test_timeouts_and_absolute_sample_schedule(self):
        fake = FakeClock()
        source = self.make_source(fake)
        self.addCleanup(source.disconnect)
        source.connect()
        source.start()

        self.assertEqual(source.read(0).sequence, 0)
        self.assertIsNone(source.read(0.04))
        self.assertAlmostEqual(fake.now, 0.04)

        sample = source.read(0.1)
        self.assertEqual(sample.sequence, 1)
        self.assertAlmostEqual(sample.sample_time_s, 0.1)
        self.assertAlmostEqual(sample.receive_time_s, 0.1)

        fake.now = 0.25
        delayed = source.read(0)
        self.assertAlmostEqual(delayed.sample_time_s, 0.2)
        self.assertAlmostEqual(delayed.receive_time_s, 0.25)

        following = source.read(0.1)
        self.assertAlmostEqual(following.sample_time_s, 0.3)
        self.assertAlmostEqual(following.receive_time_s, 0.3)

    def test_polling_cadence_does_not_change_seeded_values(self):
        def collect(delayed):
            fake = FakeClock()
            source = self.make_source(
                fake, seed=123, noise_std_n=2.0
            )
            source.connect()
            source.start()
            samples = []

            try:
                samples.append(source.read(0))
                if delayed:
                    fake.now = 0.35

                while len(samples) < 5:
                    sample = source.read(0.1)
                    if sample is not None:
                        samples.append(sample)
            finally:
                source.disconnect()

            return samples

        regular = collect(False)
        delayed = collect(True)

        np.testing.assert_array_equal(
            [sample.force_n for sample in regular],
            [sample.force_n for sample in delayed],
        )
        np.testing.assert_array_equal(
            [sample.sample_time_s for sample in regular],
            [sample.sample_time_s for sample in delayed],
        )
        self.assertAlmostEqual(
            delayed[1].receive_time_s, 0.35
        )

    def test_backlog_overflow_stops_acquisition(self):
        fake = FakeClock()
        source = self.make_source(
            fake, max_backlog_samples=2
        )
        self.addCleanup(source.disconnect)
        source.connect()
        source.start()
        source.read(0)
        fake.now = 0.5

        with self.assertRaises(BufferError):
            source.read(0)
        with self.assertRaises(RuntimeError):
            source.read(0)


if __name__ == "__main__":
    unittest.main()
