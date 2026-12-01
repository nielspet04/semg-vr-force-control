"""Known-relationship synthetic features; no real EMG accuracy claim."""

from copy import deepcopy
from dataclasses import replace
import unittest

import numpy as np
from threadpoolctl import threadpool_limits

from semg_vr.calibration.dataset import Block, WindowInfo
from semg_vr.models.feature_extraction import FeatureDataset
from semg_vr.models.training import force_metrics, train_candidate

from test_calibration_dataset import example_dataset, validate


def synthetic_features():
    base = example_dataset()
    counts = (96, 32, 16)
    split_names = ("train", "validation", "final_check")
    features = []
    labels = []
    rows = []
    intervals = []
    blocks = []

    for block_index, (count, split) in enumerate(zip(counts, split_names)):
        origin = 10.0 + 20.0 * block_index
        block_id = f"{split}-001"
        blocks.append(Block(block_id, split, origin, origin + 15.0))

        # Deterministic independent blocks with a known force relationship.
        extent = 1.0 if split == "train" else 0.97
        x = np.linspace(-extent, extent, count)
        block_features = np.zeros((count, 1024), dtype=np.float32)
        block_features[:, 0] = 10.0 + 2.0 * x
        block_features[:, 1] = x**2
        block_features[:, 2] = np.sin(x)
        features.append(block_features)
        labels.append(0.75 + 0.55 * x)

        for index in range(count):
            start = origin + 0.1 * index
            sample = int(round(start * 500))
            rows.append(WindowInfo(
                example_id=f"{block_id}:{index}",
                participant_id="P001",
                session_id="S001",
                block_id=block_id,
                split=split,
                source_id="recording",
                start_sample=sample,
                end_sample=sample + 100,
                quality_valid=True,
            ))
            intervals.append((start, start + 0.2))

    targets = np.concatenate(labels)
    provenance = deepcopy(base.provenance)
    provenance["feature_origin"] = (
        "Known synthetic relationship; CNN not used; checksum is a placeholder"
    )
    data = replace(
        base,
        blocks=tuple(blocks),
        rows=tuple(rows),
        windows=np.zeros((len(rows), 8, 100, 1), dtype=np.float32),
        force_N=targets * base.reference_N + base.zero_offset_N,
        targets_normalized=targets,
        intervals_s=np.asarray(intervals, dtype=np.float64),
        provenance=provenance,
    )
    checked = validate(data)
    if checked.exclusions:
        raise AssertionError(checked.report())

    return FeatureDataset(
        features=np.concatenate(features),
        dataset=checked.dataset,
        accepted_indices=checked.accepted_indices,
        validation_report=checked.report(),
        cnn_sha256="0" * 64,
    )


class TrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.features = synthetic_features()
        cls.candidate = train_candidate(
            cls.features, expected_participant_id="P001"
        )

    def test_known_relationship_is_learned(self):
        metrics = self.candidate.validation_metrics
        self.assertTrue(self.candidate.metadata["converged"])
        self.assertLess(metrics["mae_pp"], 3.0)
        self.assertLess(metrics["rmse_pp"], 4.0)
        self.assertGreater(metrics["r2"], 0.95)

    def test_scaler_uses_training_rows_only(self):
        data = self.features
        train = np.array([r.split == "train" for r in data.dataset.rows])
        validation = np.array([
            r.split == "validation" for r in data.dataset.rows
        ])

        expected_mean = data.features[train].astype(np.float64).mean(axis=0)
        np.testing.assert_allclose(
            self.candidate.scaler.mean_, expected_mean
        )
        self.assertEqual(self.candidate.scaler.n_samples_seen_, train.sum())

        changed = data.features.copy()
        changed[validation] += 1000.0
        other = train_candidate(
            replace(data, features=changed),
            expected_participant_id="P001",
        )
        np.testing.assert_array_equal(
            self.candidate.scaler.mean_, other.scaler.mean_
        )
        for before, after in zip(self.candidate.mlp.coefs_, other.mlp.coefs_):
            np.testing.assert_array_equal(before, after)

    def test_final_check_cannot_change_training_or_validation_results(self):
        original = self.features
        final = np.array([
            row.split == "final_check" for row in original.dataset.rows
        ])
        changed_features = original.features.copy()
        changed_features[final] += 1_000_000.0

        targets = original.dataset.targets_normalized.copy()
        targets[final] = 100.0
        forces = original.dataset.force_N.copy()
        forces[final] = (
            targets[final] * original.dataset.reference_N
            + original.dataset.zero_offset_N
        )
        changed_dataset = replace(
            original.dataset,
            targets_normalized=targets,
            force_N=forces,
        )
        other = train_candidate(
            replace(
                original,
                features=changed_features,
                dataset=changed_dataset,
            ),
            expected_participant_id="P001",
        )
        self.assertEqual(
            self.candidate.validation_metrics, other.validation_metrics
        )
        for before, after in zip(self.candidate.mlp.coefs_, other.mlp.coefs_):
            np.testing.assert_array_equal(before, after)

    def test_above_one_labels_and_predictions_are_preserved(self):
        self.assertGreater(
            self.features.dataset.targets_normalized.max(), 1.0
        )
        mask = np.array([
            row.split == "validation" for row in self.features.dataset.rows
        ])
        with threadpool_limits(limits=1):
            predictions = self.candidate.mlp.predict(
                self.candidate.scaler.transform(self.features.features[mask])
            )
        self.assertGreater(predictions.max(), 1.0)
        self.assertGreater(
            self.candidate.validation_metrics["force_ranges"]
            ["100_percent_and_above"]["count"],
            0,
        )

    def test_mixed_block_assignments_rejected(self):
        data = self.features.dataset
        rows = list(data.rows)
        rows[0] = replace(rows[0], split="validation")
        with self.assertRaisesRegex(ValueError, "whole-block"):
            train_candidate(
                replace(
                    self.features,
                    dataset=replace(data, rows=tuple(rows)),
                ),
                expected_participant_id="P001",
            )

    def test_wrong_participant_rejected(self):
        with self.assertRaisesRegex(ValueError, "Participant"):
            train_candidate(
                self.features, expected_participant_id="P002"
            )

    def test_missing_validation_blocks_rejected(self):
        data = self.features.dataset
        rows = tuple(
            replace(row, split="train")
            if row.split == "validation" else row
            for row in data.rows
        )
        blocks = tuple(
            replace(block, split="train")
            if block.split == "validation" else block
            for block in data.blocks
        )
        with self.assertRaisesRegex(ValueError, "validation blocks"):
            train_candidate(
                replace(
                    self.features,
                    dataset=replace(data, rows=rows, blocks=blocks),
                ),
                expected_participant_id="P001",
            )


class MetricTests(unittest.TestCase):
    def test_percentage_points_newtons_bias_and_ranges(self):
        metrics = force_metrics(
            [0.0, 0.5, 1.2],
            [0.1, 0.4, 1.3],
            reference_N=200.0,
        )
        self.assertAlmostEqual(metrics["mae_pp"], 10.0)
        self.assertAlmostEqual(metrics["rmse_pp"], 10.0)
        self.assertAlmostEqual(metrics["bias_pp"], 10.0 / 3.0)
        self.assertAlmostEqual(metrics["mae_N"], 20.0)
        self.assertAlmostEqual(metrics["bias_N"], 20.0 / 3.0)
        self.assertEqual(
            metrics["force_ranges"]["100_percent_and_above"]["count"], 1
        )
        self.assertIsNone(
            metrics["force_ranges"]["10_to_30_percent"]["mae_N"]
        )

    def test_r2_omitted_for_constant_and_nearly_constant_targets(self):
        for targets in ([0.4], [0.4, 0.4], [0.4, 0.401]):
            with self.subTest(targets=targets):
                result = force_metrics(
                    targets, targets, reference_N=200.0
                )
                self.assertIsNone(result["r2"])
                self.assertIsNotNone(result["r2_omission_reason"])


if __name__ == "__main__":
    unittest.main()
