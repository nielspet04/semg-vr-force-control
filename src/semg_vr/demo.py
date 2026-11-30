"""Generate synthetic force tracking and a reproducible run folder."""

import argparse
import csv
import hashlib
import json
import math
import platform
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from semg_vr import __version__
from semg_vr.analysis.metrics import tracking_metrics


def _validate(config: dict) -> None:
    positive = ("sample_rate_hz", "duration_s", "settling_time_s")
    nonnegative = ("target_force_n", "noise_std_n", "tolerance_n")
    for key in positive + nonnegative + ("initial_bias_n",):
        value = config.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{key} must be a number")
        if not math.isfinite(value):
            raise ValueError(f"{key} must be finite")
        if key in positive and value <= 0:
            raise ValueError(f"{key} must be positive")
        if key in nonnegative and value < 0:
            raise ValueError(f"{key} must be nonnegative")
    if type(config.get("seed")) is not int:
        raise ValueError("seed must be an integer")
    count = config["sample_rate_hz"] * config["duration_s"]
    if not math.isfinite(count) or not 1 <= count <= 1_000_000:
        raise ValueError("Demo must produce between 1 and 1,000,000 samples")


def synthetic_samples(config: dict) -> list[dict[str, float]]:
    """Produce artificial force values; there is no sEMG model here."""
    _validate(config)
    rng = random.Random(config["seed"])
    rows = []
    for index in range(int(config["sample_rate_hz"] * config["duration_s"])):
        elapsed = index / config["sample_rate_hz"]
        target = config["target_force_n"]
        force = max(
            0.0,
            target
            + config["initial_bias_n"] * math.exp(-elapsed / config["settling_time_s"])
            + rng.gauss(0, config["noise_std_n"]),
        )
        rows.append({"elapsed_s": elapsed, "target_force_n": target, "synthetic_force_n": force})
    return rows


def _git_state() -> dict:
    """Resolve provenance next to this source, independent of caller's cwd."""
    try:
        source_dir = Path(__file__).resolve().parent
        sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=source_dir, stderr=subprocess.DEVNULL, text=True
        ).strip()
        status = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=source_dir,
            stderr=subprocess.DEVNULL, text=True
        ).strip()
        return {"commit": sha, "dirty": bool(status)}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_demo(config_path: Path, output: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    rows = synthetic_samples(config)
    metrics = tracking_metrics(
        [r["target_force_n"] for r in rows],
        [r["synthetic_force_n"] for r in rows],
        tolerance_n=config["tolerance_n"],
    )
    # Refuse to overwrite an earlier run, even an existing empty directory.
    output.mkdir(parents=True, exist_ok=False)
    samples_path = output / "samples.csv"
    with samples_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metrics_path = output / "metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "data_kind": "synthetic",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "package_version": __version__,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "git": _git_state(),
        "command": sys.argv,
        "config": config,
        "config_file_sha256": _sha256(config_path),
        "artifacts_sha256": {p.name: _sha256(p) for p in (samples_path, metrics_path)},
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/demo.json"))
    parser.add_argument("--output", type=Path, required=True, help="New run directory")
    args = parser.parse_args()
    try:
        metrics = run_demo(args.config, args.output)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Demo failed: {error}\n")
    print(json.dumps(metrics, indent=2))
    print(f"Synthetic run saved to {args.output}")


if __name__ == "__main__":
    main()
