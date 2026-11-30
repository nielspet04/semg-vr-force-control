# Poster material

`calibration-process-poster.pdf` is the historical one-page A3 calibration concept from the Thesis workspace. It is a technical process sketch, not an approved participant protocol or the final thesis poster. Its proposed timings, maximum-squeeze procedure, and thresholds require review; they do not supersede the newer [pipeline plan](../../docs/planning/hand-dynamometer-pipeline-plan.md).

`generate_calibration_poster.py` retains that historical content but uses portable built-in Helvetica fonts instead of Windows-only Arial paths. It is safe to import and writes to an explicit new output path. The imported PDF itself is unchanged.

```bash
python -m pip install -r docs/requirements.txt
python presentations/poster/generate_calibration_poster.py --output results/poster/calibration-concept-review.pdf
```

Keep a new output filename for each revision. The generator refuses to overwrite an existing file. Future publication material should use reviewed figures and the actual agreed protocol.
