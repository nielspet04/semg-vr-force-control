"""Conformance against fixed outputs generated from the original thesis code."""

import csv
import hashlib
import json
import math
from pathlib import Path
import unittest

from semg_vr.processing.baseline_biquad import make_baseline_filters


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "baseline_preprocessing"


def filter_rows(rows, filters):
    result = []
    for row in rows:
        output = [float(value) for value in row]
        for ch in range(8):
            for filter_ in filters:
                output[ch] = filter_.process(output[ch], ch)
        result.append(output)
    return result


class BaselinePreprocessingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (FIXTURES / "raw_filtered.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cls.raw = [[float(row[f"raw_{ch}"]) for ch in range(8)] for row in rows]
        cls.expected = [
            [float(row[f"filtered_{ch}"]) for ch in range(8)] for row in rows
        ]
        cls.metadata = json.loads((FIXTURES / "metadata.json").read_text(encoding="utf-8"))

    def assert_outputs_match(self, actual):
        self.assertEqual(len(actual), len(self.expected))
        for i, (actual_row, expected_row) in enumerate(zip(actual, self.expected)):
            self.assertEqual(len(actual_row), 8)
            for ch, (a, e) in enumerate(zip(actual_row, expected_row)):
                self.assertTrue(
                    math.isclose(a, e, rel_tol=1e-12, abs_tol=1e-12),
                    f"sample={i}, channel={ch}: {a!r} != {e!r}",
                )

    def test_matches_original_reference_and_keeps_channels_independent(self):
        actual = filter_rows(self.raw, make_baseline_filters())
        self.assert_outputs_match(actual)
        # The deliberately silent channel must stay silent despite activity
        # on every other channel (detects accidental sharing of channel state).
        self.assertTrue(all(row[7] == 0.0 for row in actual))

    def test_chunk_boundaries_preserve_state(self):
        filters = make_baseline_filters()
        actual = []
        boundaries = self.metadata["fixture"]["chunk_boundaries"]
        for start, end in zip(boundaries, boundaries[1:]):
            actual.extend(filter_rows(self.raw[start:end], filters))
        self.assert_outputs_match(actual)

    def test_reinitialization_clears_state(self):
        used = make_baseline_filters()
        filter_rows(self.raw, used)
        fresh = make_baseline_filters()
        self.assertTrue(all(f is not g for f, g in zip(used, fresh)))
        self.assertTrue(all(all(x == 0.0 for x in f.z1 + f.z2) for f in fresh))
        self.assert_outputs_match(filter_rows(self.raw, fresh))

    def test_preprocessing_id_and_fixture_integrity(self):
        config = self.metadata["config"]
        canonical = json.dumps(
            config, sort_keys=True, separators=(",", ":"),
            ensure_ascii=True, allow_nan=False,
        ).encode("utf-8")
        self.assertEqual(
            self.metadata["preprocessing_id"],
            "sha256:" + hashlib.sha256(canonical).hexdigest(),
        )
        module = ROOT / "src" / "semg_vr" / "processing" / "baseline_biquad.py"
        self.assertEqual(
            hashlib.sha256(module.read_text(encoding="utf-8").encode("utf-8")).hexdigest(),
            config["implementation_sha256_lf"],
        )
        fixture = FIXTURES / self.metadata["fixture"]["file"]
        self.assertEqual(
            hashlib.sha256(fixture.read_text(encoding="utf-8").encode("utf-8")).hexdigest(),
            self.metadata["fixture"]["sha256_lf"],
        )
        self.assertEqual(len(self.raw), self.metadata["fixture"]["sample_count"])


if __name__ == "__main__":
    unittest.main()
