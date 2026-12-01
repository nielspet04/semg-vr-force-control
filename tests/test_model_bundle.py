"""Persistence/metadata/inference orchestration; synthetic accuracy is not EMG accuracy."""

from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from semg_vr.models.bundle import create_bundle, load_bundle, save_bundle, validate_bundle
from semg_vr.models.feature_extraction import extract_features, file_sha256
from semg_vr.models.prediction import ForcePredictor
from semg_vr.models.runtime import dependency_versions
from semg_vr.models.training import train_candidate

from test_calibration_dataset import CONFIG, example_dataset, validate
from test_training import synthetic_features


ROOT = Path(__file__).resolve().parents[1]
CNN_PATH = ROOT / "models/checkpoints/og_fine_tune.h5"
LOADER = "semg_vr.models.prediction.load_feature_extractor"


class FakeExtractor:
    input_shape = (None, 8, 100, 1)
    output_shape = (None, 1024)
    layers = (SimpleNamespace(name="dense_8"),)
    trainable = False
    trainable_weights = ()

    def __init__(self):
        self.calls = []

    def __call__(self, windows, *, training):
        self.calls.append((len(windows), training))
        x = windows[:, 0, 0, 0]
        features = np.zeros((len(windows), 1024), dtype=np.float32)
        features[:, 0] = 10 + 2 * x
        features[:, 1] = x**2
        features[:, 2] = np.sin(x)
        return features


class BundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.features = synthetic_features()
        cls.candidate = train_candidate(cls.features, expected_participant_id="P001")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.cnn = self.root / "fake-cnn.h5"
        self.cnn.write_bytes(b"orchestration only; this is not a CNN")
        metadata = deepcopy(self.candidate.metadata)
        metadata["cnn_sha256"] = file_sha256(self.cnn)
        self.bundle = create_bundle(replace(self.candidate, metadata=metadata))

    def predictor(self, bundle=None):
        return ForcePredictor(bundle or self.bundle, self.cnn, expected_participant_id="P001")

    def windows(self):
        windows = np.zeros((5, 8, 100, 1), dtype=np.float32)
        windows[:, 0, 0, 0] = [-1, -0.5, 0, 0.5, 1]
        return windows

    def rewrite_manifest(self, path, mutate):
        manifest_path = path / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        mutate(manifest)
        payload = json.dumps(manifest, allow_nan=False).encode()
        manifest_path.write_bytes(payload)
        (path / "COMPLETE").write_text(json.dumps({
            "manifest_sha256": hashlib.sha256(payload).hexdigest(),
        }))

    def test_roundtrip_estimator_predictions_and_metadata(self):
        saved = save_bundle(self.bundle, self.root / "bundles")
        loaded = load_bundle(saved)
        self.assertEqual(self.bundle.metadata, loaded.metadata)
        validation = self.features.features[96:128].astype(np.float64)
        with threadpool_limits(limits=1):
            before = self.bundle.mlp.predict(self.bundle.scaler.transform(validation))
            after = loaded.mlp.predict(loaded.scaler.transform(validation))
        np.testing.assert_allclose(before, after, rtol=1e-12, atol=1e-12)
        self.assertEqual(loaded.metadata["rows"][0]["start_sample"], 5000)
        self.assertEqual(loaded.metadata["reserved_final_check_block_ids"], ["final_check-001"])

    def test_direct_and_reloaded_label_free_prediction_and_force_convention(self):
        path = save_bundle(self.bundle, self.root / "bundles")
        loaded = load_bundle(path)
        fake = FakeExtractor()
        with patch(LOADER, return_value=fake), patch.object(MLPRegressor, "fit") as fit_mlp, \
                patch.object(StandardScaler, "fit") as fit_scaler:
            first = self.predictor().predict(self.windows(), preprocessing_config=CONFIG, batch_size=2)
            second = self.predictor(loaded).predict(self.windows(), preprocessing_config=CONFIG, batch_size=2)
        fit_mlp.assert_not_called()
        fit_scaler.assert_not_called()
        self.assertEqual(fake.calls, [(2, False), (2, False), (1, False)] * 2)
        np.testing.assert_allclose(first.normalized_force, second.normalized_force, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(first.zero_corrected_force_N,
                                   first.normalized_force * self.bundle.metadata["reference_N"])
        self.assertGreater(first.normalized_force.max(), 1)
        self.assertEqual(first.bundle_id, loaded.bundle_id)
        self.assertFalse(first.normalized_force.flags.writeable)

    def test_negative_prediction_also_remains_unclipped(self):
        bundle = deepcopy(self.bundle)
        bundle.mlp.coefs_[-1][:] = 0
        bundle.mlp.intercepts_[-1][:] = -0.25
        with patch(LOADER, return_value=FakeExtractor()):
            result = self.predictor(bundle).predict(self.windows(), preprocessing_config=CONFIG)
        np.testing.assert_array_equal(result.normalized_force, np.full(5, -0.25))
        np.testing.assert_array_equal(result.zero_corrected_force_N, np.full(5, -50))

    def test_previous_bundles_preserved_and_same_id_never_overwritten(self):
        path = save_bundle(self.bundle, self.root)
        before = {p.name: p.read_bytes() for p in path.iterdir()}
        with self.assertRaises(FileExistsError):
            save_bundle(self.bundle, self.root)
        next_bundle = create_bundle(self.candidate)
        next_path = save_bundle(next_bundle, self.root)
        self.assertNotEqual(path, next_path)
        self.assertEqual(before, {p.name: p.read_bytes() for p in path.iterdir()})

    def test_failed_write_is_rejected_and_previous_bundle_survives(self):
        previous = save_bundle(self.bundle, self.root)
        next_bundle = create_bundle(self.candidate)
        with patch("semg_vr.models.bundle.pickle.dumps", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                save_bundle(next_bundle, self.root)
        failed = self.root / next_bundle.bundle_id
        self.assertTrue((failed / "INCOMPLETE").exists())
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            load_bundle(failed)
        self.assertEqual(load_bundle(previous).bundle_id, self.bundle.bundle_id)
        with self.assertRaises(FileExistsError):
            save_bundle(next_bundle, self.root)

    def test_missing_completion_or_payload_and_corruption_rejected(self):
        for scenario in ("completion", "manifest", "estimators", "missing-payload"):
            with self.subTest(scenario=scenario):
                bundle = create_bundle(self.candidate)
                path = save_bundle(bundle, self.root)
                if scenario == "completion":
                    (path / "COMPLETE").unlink()
                elif scenario == "missing-payload":
                    (path / "estimators.pkl").unlink()
                else:
                    target = path / ("manifest.json" if scenario == "manifest" else "estimators.pkl")
                    target.write_bytes(target.read_bytes() + b"corrupt")
                with patch("semg_vr.models.bundle.pickle.loads") as deserialize:
                    with self.assertRaises(ValueError):
                        load_bundle(path)
                deserialize.assert_not_called()

    def test_incompatible_metadata_rejected_before_deserialization(self):
        for key, value in (("schema_version", 2), ("feature_layer", "wrong"),
                           ("feature_count", 8), ("input_shape", [9, 100, 1]), ("reference_N", 0),
                           ("preprocessing_id", "sha256:wrong"),
                           ("dependency_policy", "best-effort"),
                           ("training_block_ids", ["validation-001"]),
                           ("rows", []), ("participant_id", "P999"),
                           ("dataset_validation_report", {})):
            with self.subTest(key=key):
                path = save_bundle(create_bundle(self.candidate), self.root)
                self.rewrite_manifest(path, lambda m: m["metadata"].update({key: value}))
                with patch("semg_vr.models.bundle.pickle.loads") as deserialize:
                    with self.assertRaises(ValueError):
                        load_bundle(path)
                deserialize.assert_not_called()

    def test_dependency_policy_allows_python_patch_only(self):
        actual = dependency_versions()
        cases = [(name, "0.0.0") for name in actual if name != "python"]
        cases += [("python", "0.0.0")]
        for name, value in cases:
            with self.subTest(name=name):
                path = save_bundle(create_bundle(self.candidate), self.root)
                self.rewrite_manifest(path, lambda m: m["metadata"]["dependencies"].update({name: value}))
                with patch("semg_vr.models.bundle.pickle.loads") as deserialize:
                    with self.assertRaisesRegex(ValueError, "dependency"):
                        load_bundle(path)
                deserialize.assert_not_called()
        path = save_bundle(self.bundle, self.root)
        py_patch = ".".join(actual["python"].split(".")[:2] + ["999"])
        self.rewrite_manifest(path, lambda m: m["metadata"]["dependencies"].update({"python": py_patch}))
        self.assertEqual(load_bundle(path).bundle_id, self.bundle.bundle_id)

    def test_malformed_estimator_state_rejected_on_loading(self):
        import pickle
        mutations = (
            lambda b: setattr(b.scaler, "n_features_in_", 7),
            lambda b: setattr(b.scaler, "n_samples_seen_", 10000),
            lambda b: b.scaler.scale_.fill(2),
            lambda b: b.mlp.coefs_[0].fill(np.nan),
            lambda b: setattr(b.mlp, "activation", "relu"),
            lambda b: setattr(b.mlp, "n_outputs_", 2),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                path = save_bundle(create_bundle(self.candidate), self.root)
                invalid = deepcopy(self.bundle)
                mutate(invalid)
                payload = pickle.dumps({"mlp": invalid.mlp, "scaler": invalid.scaler}, protocol=5)
                (path / "estimators.pkl").write_bytes(payload)
                self.rewrite_manifest(path, lambda m: m["estimators"].update({
                    "sha256": hashlib.sha256(payload).hexdigest(),
                }))
                with self.assertRaises(ValueError):
                    load_bundle(path)

    def test_incompatible_cnn_and_participant_rejected_before_loading(self):
        self.cnn.write_bytes(b"wrong model")
        with patch(LOADER) as loader:
            with self.assertRaisesRegex(ValueError, "checksum"):
                self.predictor()
            with self.assertRaisesRegex(ValueError, "Participant"):
                ForcePredictor(self.bundle, self.cnn, expected_participant_id="P002")
        loader.assert_not_called()

    def test_extractor_contract_rejected(self):
        for name, value in (("input_shape", (None, 100, 8, 1)), ("output_shape", (None, 8)),
                            ("layers", (SimpleNamespace(name="other"),)),
                            ("trainable", True), ("trainable_weights", (1,))):
            with self.subTest(name=name):
                fake = FakeExtractor()
                setattr(fake, name, value)
                with patch(LOADER, return_value=fake):
                    with self.assertRaises(ValueError):
                        self.predictor()

    def test_invalid_windows_preprocessing_and_batch_sizes(self):
        invalid = ([], np.empty((0, 8, 100, 1), dtype=np.float32),
                   np.zeros((1, 100, 8, 1), dtype=np.float32), self.windows().astype(np.float64),
                   np.full((1, 8, 100, 1), np.nan, dtype=np.float32),
                   np.full((1, 8, 100, 1), np.inf, dtype=np.float32),
                   np.zeros((8, 100, 1), dtype=np.float32))
        fake = FakeExtractor()
        with patch(LOADER, return_value=fake):
            predictor = self.predictor()
            for windows in invalid:
                with self.subTest(shape=getattr(windows, "shape", None)):
                    with self.assertRaises(ValueError):
                        predictor.predict(windows, preprocessing_config=CONFIG)
            for config in (None, {}, {**CONFIG, "hop_samples": 99}):
                with self.assertRaises(ValueError):
                    predictor.predict(self.windows(), preprocessing_config=config)
            for size in (True, 0, -1, 1.5):
                with self.assertRaises(ValueError):
                    predictor.predict(self.windows(), preprocessing_config=CONFIG, batch_size=size)
        self.assertEqual(fake.calls, [])

    def test_changed_cnn_file_and_bad_outputs_rejected(self):
        with patch(LOADER, return_value=FakeExtractor()):
            predictor = self.predictor()
        for output in (np.zeros((5, 8)), np.full((5, 1024), np.nan)):
            with self.subTest(shape=output.shape):
                with patch.object(FakeExtractor, "__call__", return_value=output):
                    with self.assertRaisesRegex(ValueError, "invalid features"):
                        predictor.predict(self.windows(), preprocessing_config=CONFIG)
        with patch.object(MLPRegressor, "predict", return_value=np.full(5, np.inf)):
            with self.assertRaisesRegex(ValueError, "invalid predictions"):
                predictor.predict(self.windows(), preprocessing_config=CONFIG)
        with patch("semg_vr.models.prediction.file_sha256",
                   side_effect=[self.bundle.metadata["cnn_sha256"], "0" * 64]):
            with self.assertRaisesRegex(ValueError, "checksum"):
                predictor.predict(self.windows(), preprocessing_config=CONFIG)
        self.cnn.write_bytes(b"changed after predictor initialization")
        with self.assertRaisesRegex(ValueError, "checksum"):
            predictor.predict(self.windows(), preprocessing_config=CONFIG)

    def test_bundle_is_snapshot_of_candidate(self):
        candidate = deepcopy(self.candidate)
        bundle = create_bundle(candidate)
        candidate.metadata["reference_N"] = 9999
        candidate.scaler.mean_[:] = 99
        self.assertEqual(bundle.metadata["reference_N"], 200)
        self.assertFalse(np.all(bundle.scaler.mean_ == 99))
        validate_bundle(bundle)
        bundle.metadata["input_shape"][0] = 9
        with self.assertRaisesRegex(ValueError, "dimensions"):
            validate_bundle(bundle)
        validate_bundle(create_bundle(self.candidate))

    def test_nonempty_exclusion_report_survives_training_and_reload(self):
        count = len(self.features.dataset.rows)
        report = {
            "input_rows": count + 1, "accepted_rows": count, "excluded_rows": 1,
            "reason_counts": {"nonfinite_emg": 1},
            "exclusions": [{"row_index": 0, "example_id": "excluded-original-row",
                            "reasons": ["nonfinite_emg"]}],
        }
        features = replace(self.features, validation_report=report,
                           accepted_indices=tuple(range(1, count + 1)))
        candidate = train_candidate(features, expected_participant_id="P001")
        bundle = load_bundle(save_bundle(create_bundle(candidate), self.root))
        self.assertEqual(bundle.metadata["dataset_validation_report"], report)
        self.assertEqual(bundle.metadata["accepted_input_indices"], list(range(1, count + 1)))

    def test_deterministic_known_relationship_training(self):
        repeated = train_candidate(self.features, expected_participant_id="P001")
        self.assertEqual(repeated.validation_metrics, self.candidate.validation_metrics)
        self.assertLess(repeated.validation_metrics["mae_pp"], 3)
        for first, second in zip(self.candidate.mlp.coefs_, repeated.mlp.coefs_):
            np.testing.assert_array_equal(first, second)


@unittest.skipUnless(CNN_PATH.is_file() and importlib.util.find_spec("tensorflow") is not None,
                     "Requires local CNN weights and TensorFlow")
class ActualCNNBundleTests(unittest.TestCase):
    def test_actual_cnn_train_save_reload_predict(self):
        data = example_dataset()
        data.windows[:] = np.random.default_rng(42).normal(0, 0.01, size=data.windows.shape)
        checked = validate(data)
        features = extract_features(checked, CNN_PATH,
                                    expected_preprocessing_id=checked.dataset.preprocessing_id)
        bundle = create_bundle(train_candidate(features, expected_participant_id="P001"))
        # New windows; no measured-force labels supplied to prediction.
        new_windows = np.random.default_rng(43).normal(0, 0.01, size=(3, 8, 100, 1)).astype(np.float32)
        first = ForcePredictor(bundle, CNN_PATH, expected_participant_id="P001").predict(
            new_windows, preprocessing_config=CONFIG, batch_size=2,
        )
        with tempfile.TemporaryDirectory() as temporary:
            loaded = load_bundle(save_bundle(bundle, temporary))
        second = ForcePredictor(loaded, CNN_PATH, expected_participant_id="P001").predict(
            new_windows, preprocessing_config=CONFIG, batch_size=2,
        )
        self.assertTrue(np.isfinite(first.normalized_force).all())
        np.testing.assert_allclose(first.normalized_force, second.normalized_force, rtol=1e-10, atol=1e-12)
        np.testing.assert_allclose(first.zero_corrected_force_N, second.zero_corrected_force_N,
                                   rtol=1e-10, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
