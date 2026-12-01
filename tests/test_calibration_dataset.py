"""Synthetic contract checks; no EMG accuracy or CNN claim."""

from dataclasses import replace
import json
from pathlib import Path
import unittest

import numpy as np

from semg_vr.calibration.dataset import (
    Block, SessionDataset, WindowInfo, preprocessing_id, validate_dataset,
)


ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads(
    (ROOT / "tests/fixtures/baseline_preprocessing/metadata.json")
    .read_text(encoding="utf-8")
)["config"]


def example_dataset():
    blocks = tuple(
        Block(f"b{i}", split, 10.0 + i, 11.0 + i)
        for i, split in enumerate(("train", "validation", "final_check"))
    )
    rows = tuple(
        WindowInfo(
            f"e{i}", "P001", "S001", block.block_id, block.split,
            "recording", i * 500, i * 500 + 100, True,
        )
        for i, block in enumerate(blocks)
    )
    return SessionDataset(
        schema_version=1,
        participant_id="P001",
        session_id="S001",
        synthetic=True,
        reference_N=200.0,
        zero_offset_N=5.0,
        preprocessing_id=preprocessing_id(CONFIG),
        preprocessing_config=CONFIG,
        provenance={
            "builder_version": "synthetic-fixture-v1",
            "alignment_config": {"method": "synthetic_window_mean"},
            "sources": {"recording": {"sha256": "0" * 64}},
        },
        blocks=blocks,
        rows=rows,
        windows=np.zeros((3, 8, 100, 1), dtype=np.float32),
        force_N=np.array([5.0, 85.0, 245.0]),
        targets_normalized=np.array([0.0, 0.4, 1.2]),
        intervals_s=np.array([[10.0, 10.2], [11.0, 11.2], [12.0, 12.2]]),
    )


def validate(data):
    return validate_dataset(
        data,
        expected_participant_id="P001",
        expected_session_id="S001",
        expected_preprocessing_config=CONFIG,
    )


class DatasetTests(unittest.TestCase):
    def test_hash_matches_existing_fixture(self):
        metadata = json.loads(
            (ROOT / "tests/fixtures/baseline_preprocessing/metadata.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(preprocessing_id(CONFIG), metadata["preprocessing_id"])

    def test_valid_dataset_preserves_above_one_and_provenance(self):
        original = example_dataset()
        result = validate(original)
        self.assertEqual(result.accepted_indices, (0, 1, 2))
        self.assertEqual(result.exclusions, ())
        self.assertEqual(result.dataset.targets_normalized[2], 1.2)
        self.assertEqual(result.dataset.provenance, original.provenance)
        self.assertIsNot(result.dataset.provenance, original.provenance)
        self.assertFalse(result.dataset.windows.flags.writeable)
        original.windows[0] = 9
        self.assertEqual(float(result.dataset.windows[0].sum()), 0.0)

    def test_structural_errors_are_rejected(self):
        data = example_dataset()
        bad_rows = (replace(data.rows[0], split="validation"),) + data.rows[1:]
        mixed_rows = (replace(data.rows[0], participant_id="P002"),) + data.rows[1:]
        mixed_sessions = (replace(data.rows[0], session_id="S002"),) + data.rows[1:]
        cases = (
            replace(data, windows=data.windows.astype(np.float64)),
            replace(data, force_N=data.force_N[:2]),
            replace(data, participant_id="P002"),
            replace(data, session_id="S002"),
            replace(data, preprocessing_id="sha256:wrong"),
            replace(data, preprocessing_config={**CONFIG, "hop_samples": 10}),
            replace(data, reference_N=0),
            replace(data, rows=bad_rows),
            replace(data, rows=mixed_rows),
            replace(data, rows=mixed_sessions),
            replace(data, blocks=data.blocks + (data.blocks[0],)),
            replace(data, blocks=(
                data.blocks[0], replace(data.blocks[1], start_s=10.5),
                data.blocks[2],
            )),
        )
        for candidate in cases:
            with self.subTest(candidate=candidate.participant_id):
                with self.assertRaises(ValueError):
                    validate(candidate)

    def test_sample_overlap_across_splits_is_rejected(self):
        data = example_dataset()
        rows = list(data.rows)
        rows[1] = replace(rows[1], start_sample=50, end_sample=150)
        with self.assertRaisesRegex(ValueError, "overlap across splits"):
            validate(replace(data, rows=tuple(rows)))

    def test_exclusions_preserve_original_row_ids_and_reasons(self):
        data = example_dataset()
        data.windows[0, 0, 0, 0] = np.nan
        rows = list(data.rows)
        rows[1] = replace(
            rows[1], quality_valid=False, quality_flags=("force_gap",)
        )
        result = validate(replace(data, rows=tuple(rows)))
        self.assertEqual(result.accepted_indices, (2,))
        self.assertEqual(
            [item.example_id for item in result.exclusions], ["e0", "e1"]
        )
        report = result.report()
        self.assertEqual(report["excluded_rows"], 2)
        self.assertEqual(report["reason_counts"]["nonfinite_emg"], 1)
        self.assertEqual(report["reason_counts"]["track_b_quality_invalid"], 1)
        self.assertEqual(report["reason_counts"]["quality:force_gap"], 1)
        self.assertEqual(result.dataset.rows[0].example_id, "e2")

    def test_bad_labels_and_intervals_are_reported(self):
        data = example_dataset()
        data.force_N[0] = np.inf
        data.targets_normalized[1] = 0.9
        data.intervals_s[2] = [12.9, 13.1]
        result = validate(data)
        self.assertEqual(len(result.exclusions), 3)
        self.assertEqual(result.dataset.windows.shape, (0, 8, 100, 1))
        self.assertIn("nonfinite_force", result.exclusions[0].reasons)
        self.assertIn(
            "inconsistent_normalized_target", result.exclusions[1].reasons
        )
        self.assertIn("window_outside_block", result.exclusions[2].reasons)

    def test_overlapping_windows_within_training_block_are_allowed(self):
        data = example_dataset()
        extra = replace(
            data.rows[0], example_id="e3", start_sample=50, end_sample=150
        )
        data = replace(
            data,
            rows=data.rows + (extra,),
            windows=np.concatenate([data.windows, data.windows[:1]]),
            force_N=np.append(data.force_N, 5.0),
            targets_normalized=np.append(data.targets_normalized, 0.0),
            intervals_s=np.vstack([data.intervals_s, [10.1, 10.3]]),
        )
        self.assertEqual(validate(data).accepted_indices, (0, 1, 2, 3))


if __name__ == "__main__":
    unittest.main()
