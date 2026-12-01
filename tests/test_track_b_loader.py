"""Synthetic file-handoff checks; no device or accuracy claim."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np

from semg_vr.acquisition.dummy_session import record_dummy_session
from semg_vr.processing.dataset import build_dataset
from semg_vr.calibration.track_b import load_track_b


ROOT = Path(__file__).resolve().parents[1]
PREPROCESSING = ROOT / "tests/fixtures/baseline_preprocessing/metadata.json"


class TrackBLoaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.template.cleanup)
        cls.template_session = Path(cls.template.name) / "session"
        with redirect_stdout(StringIO()):
            record_dummy_session(cls.template_session, scenario="ramps")
        cls.arrays, cls.report = build_dataset(
            cls.template_session, PREPROCESSING
        )

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.session = Path(temporary.name) / "session"
        shutil.copytree(self.template_session, self.session)
        self.export = Path(temporary.name) / "export"
        self.export.mkdir()
        self.arrays = {k: v.copy() for k, v in type(self).arrays.items()}
        self.report = json.loads(json.dumps(type(self).report))
        self.save_export()

    def save_export(self):
        np.savez_compressed(self.export / "windows.npz", **self.arrays)
        (self.export / "report.json").write_text(
            json.dumps(self.report, allow_nan=False), encoding="utf-8"
        )

    def load(self, participant="SYNTHETIC-001"):
        return load_track_b(
            self.session, self.export, PREPROCESSING,
            participant_id=participant,
            expected_session_id="session",
        )

    def test_valid_export_preserves_rows_labels_and_provenance(self):
        checked = self.load()
        self.assertEqual(len(checked.dataset.rows), 197)
        self.assertEqual(checked.exclusions, ())
        np.testing.assert_array_equal(
            checked.dataset.targets_normalized,
            self.arrays["y_normalized"],
        )
        self.assertEqual(checked.dataset.rows[0].start_sample, 5000)
        self.assertEqual(checked.dataset.rows[0].end_sample, 5100)
        self.assertEqual(
            checked.dataset.provenance["track_b_report"], self.report
        )
        self.assertEqual(
            checked.dataset.provenance["participant_identity_origin"],
            "explicit_synthetic_assignment",
        )

    def test_modified_source_rejected(self):
        path = self.session / "events.csv"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.load()

    def test_incompatible_preprocessing_rejected(self):
        self.arrays["preprocessing_id"] = np.asarray("sha256:wrong")
        self.save_export()
        with self.assertRaisesRegex(ValueError, "preprocessing"):
            self.load()

    def test_conflicting_whole_block_split_rejected(self):
        self.arrays["split"][0] = "validation"
        self.save_export()
        with self.assertRaisesRegex(ValueError, "whole-block"):
            self.load()

    def test_invalid_window_is_reported_with_stable_identity(self):
        self.arrays["X"][0, 0, 0, 0] = np.nan
        self.save_export()
        checked = self.load()
        self.assertEqual(len(checked.dataset.rows), 196)
        self.assertEqual(checked.exclusions[0].example_id, "session:5000")
        self.assertIn("nonfinite_emg", checked.exclusions[0].reasons)

    def test_check_split_maps_to_reserved_final_check(self):
        path = self.session / "events.csv"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                ",validation", ",check"
            ),
            encoding="utf-8",
        )
        self.arrays, self.report = build_dataset(
            self.session, PREPROCESSING
        )
        self.save_export()
        checked = self.load()
        self.assertEqual(
            {r.split for r in checked.dataset.rows}, {"train", "final_check"}
        )

    def test_real_session_cannot_receive_an_invented_participant(self):
        path = self.session / "metadata.json"
        metadata = json.loads(path.read_text(encoding="utf-8"))
        metadata["synthetic"] = False
        path.write_text(json.dumps(metadata), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Real sessions require"):
            self.load()


if __name__ == "__main__":
    unittest.main()
