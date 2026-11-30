import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from semg_vr.demo import run_demo, synthetic_samples

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "demo.json"


class DemoTests(unittest.TestCase):
    def test_reproducible_artifacts_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            first, second = Path(temp) / "one", Path(temp) / "two"
            run_demo(CONFIG, first)
            run_demo(CONFIG, second)
            for name in ("samples.csv", "metrics.json"):
                self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())
            manifest = json.loads((first / "manifest.json").read_text())
            self.assertEqual(manifest["data_kind"], "synthetic")
            for name, expected in manifest["artifacts_sha256"].items():
                self.assertEqual(hashlib.sha256((first / name).read_bytes()).hexdigest(), expected)
            self.assertEqual(json.loads((first / "metrics.json").read_text())["n_samples"], 500)
            with self.assertRaises(FileExistsError):
                run_demo(CONFIG, first)

    def test_invalid_config_does_not_create_run(self):
        with tempfile.TemporaryDirectory() as temp:
            config_path, output = Path(temp) / "invalid.json", Path(temp) / "run"
            config = json.loads(CONFIG.read_text())
            config["sample_rate_hz"] = 0
            config_path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                run_demo(config_path, output)
            self.assertFalse(output.exists())

    def test_rejects_nonfinite_and_unbounded_config(self):
        for key, value in (("seed", True), ("duration_s", 0.001),
                           ("noise_std_n", -1), ("initial_bias_n", float("nan")),
                           ("duration_s", 10**9)):
            config = json.loads(CONFIG.read_text())
            config[key] = value
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    synthetic_samples(config)
