# Create:
# C:\Users\Emiel\Documents\MasterThesis\semg-vr-force-control\tests\test_feature_extraction.py
#
# Verified in memory: all 8 tests passed, including the local pretrained CNN.
# Real CNN verification used Python 3.10.11 / TensorFlow 2.12.0 / NumPy 1.23.5.

"""Synthetic extraction checks; the real CNN check makes no accuracy claim."""

from dataclasses import replace
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from semg_vr.calibration.dataset import preprocessing_id
from semg_vr.models.feature_extraction import extract_features, file_sha256

from test_calibration_dataset import CONFIG, example_dataset, validate


ROOT = Path(__file__).resolve().parents[1]
CNN_PATH = ROOT / "models/checkpoints/og_fine_tune.h5"
EXPECTED_ID = preprocessing_id(CONFIG)
LOADER = "semg_vr.models.feature_extraction.load_feature_extractor"


class FakeExtractor:
    """Deterministic stand-in, used only to test extraction orchestration."""

    trainable = False
    trainable_weights = ()

    def __init__(self):
        self.calls = []

    def __call__(self, windows, *, training):
        self.calls.append((len(windows), training))
        means = windows.mean(axis=(1, 2, 3))
        return np.repeat(means[:, None], 1024, axis=1)


class FeatureExtractionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.model_path = Path(self.temp.name) / "fake-cnn.h5"
        self.model_path.write_bytes(b"synthetic model identity only")
        data = example_dataset()
        for index in range(len(data.rows)):
            data.windows[index] = index
        self.validated = validate(data)

    def extract(self, **kwargs):
        return extract_features(
            self.validated,
            self.model_path,
            expected_preprocessing_id=EXPECTED_ID,
            **kwargs,
        )

    def test_batching_inference_mode_order_and_provenance(self):
        fake = FakeExtractor()
        with patch(LOADER, return_value=fake):
            result = self.extract(batch_size=2)

        self.assertEqual(fake.calls, [(2, False), (1, False)])
        self.assertEqual(result.features.shape, (3, 1024))
        self.assertEqual(result.features.dtype, np.dtype("float32"))
        np.testing.assert_array_equal(result.features[:, 0], [0, 1, 2])
        self.assertFalse(result.features.flags.writeable)
        self.assertIs(result.dataset, self.validated.dataset)
        self.assertEqual(result.accepted_indices, (0, 1, 2))
        self.assertEqual(result.validation_report, self.validated.report())
        self.assertEqual(result.cnn_sha256, file_sha256(self.model_path))
        self.assertEqual(result.feature_layer, "dense_8")
        self.assertEqual(result.dataset.targets_normalized[2], 1.2)
        self.assertEqual(result.dataset.rows[2].split, "final_check")

    def test_incompatible_preprocessing_rejected_before_cnn_loading(self):
        with patch(LOADER) as loader:
            with self.assertRaisesRegex(ValueError, "Preprocessing"):
                extract_features(
                    self.validated,
                    self.model_path,
                    expected_preprocessing_id="sha256:wrong",
                )
            loader.assert_not_called()

    def test_empty_dataset_rejected(self):
        data = example_dataset()
        data.windows[:] = np.nan
        empty = validate(data)
        with self.assertRaisesRegex(ValueError, "No accepted"):
            extract_features(
                empty, self.model_path,
                expected_preprocessing_id=EXPECTED_ID,
            )

    def test_invalid_batch_sizes_rejected(self):
        for size in (0, -1, True, 1.5):
            with self.subTest(batch_size=size):
                with self.assertRaises(ValueError):
                    self.extract(batch_size=size)

    def test_trainable_extractor_rejected(self):
        fake = FakeExtractor()
        fake.trainable = True
        with patch(LOADER, return_value=fake):
            with self.assertRaisesRegex(RuntimeError, "frozen"):
                self.extract()

    def test_invalid_cnn_outputs_rejected(self):
        for output in (
            np.zeros((3, 7), dtype=np.float32),
            np.full((3, 1024), np.nan, dtype=np.float32),
        ):
            with self.subTest(shape=output.shape):
                with patch(LOADER) as loader:
                    loader.return_value.trainable = False
                    loader.return_value.trainable_weights = ()
                    loader.return_value.return_value = output
                    with self.assertRaises(RuntimeError):
                        self.extract()

    def test_artifact_changes_rejected(self):
        with patch(LOADER, return_value=FakeExtractor()):
            with patch(
                "semg_vr.models.feature_extraction.file_sha256",
                side_effect=["before", "after"],
            ):
                with self.assertRaisesRegex(RuntimeError, "artifact changed"):
                    self.extract()


@unittest.skipUnless(
    CNN_PATH.is_file() and importlib.util.find_spec("tensorflow") is not None,
    "Real CNN check requires local weights and TensorFlow",
)
class RealCNNIntegrationTests(unittest.TestCase):
    def test_real_cnn_finite_and_repeatable_across_batch_sizes(self):
        data = example_dataset()
        windows = np.random.default_rng(42).normal(
            0, 0.01, size=data.windows.shape
        ).astype(np.float32)
        validated = validate(replace(data, windows=windows))

        first = extract_features(
            validated, CNN_PATH,
            expected_preprocessing_id=EXPECTED_ID, batch_size=2,
        )
        second = extract_features(
            validated, CNN_PATH,
            expected_preprocessing_id=EXPECTED_ID, batch_size=1,
        )

        self.assertEqual(first.features.shape, (3, 1024))
        self.assertTrue(np.isfinite(first.features).all())
        self.assertEqual(first.cnn_sha256, second.cnn_sha256)
        # Numerical tolerance allows normal float32 batch-computation variation.
        np.testing.assert_allclose(
            first.features, second.features, rtol=1e-5, atol=1e-6
        )


if __name__ == "__main__":
    unittest.main()
