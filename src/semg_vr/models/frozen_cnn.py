"""Load the baseline CNN without rebuilding its architecture.

Run from the repository root with the baseline environment:
    python -m semg_vr.models.frozen_cnn models/checkpoints/og_fine_tune.h5
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def load_feature_extractor(model_path: str | Path):
    """Return a frozen model mapping (N, 8, 100, 1) to (N, 1024).

    Inputs must already have the baseline channel ordering and preprocessing.
    TensorFlow is imported only when this function is called.
    """
    model_path = Path(model_path)
    if not model_path.is_file():
        raise FileNotFoundError(f"CNN artifact not found: {model_path}")

    try:
        import tensorflow as tf
    except ImportError as exc:
        raise RuntimeError(
            "The baseline CNN requires TensorFlow. Use the documented "
            "Python 3.10 / TensorFlow 2.12.0 environment; see "
            "src/semg_vr/models/README.md."
        ) from exc

    from .legacy_layers import MyMagnWarping, MyScaling

    model = tf.keras.models.load_model(
        str(model_path),
        custom_objects={"MyMagnWarping": MyMagnWarping, "MyScaling": MyScaling},
        compile=False,
    )
    if model.input_shape != (None, 8, 100, 1):
        raise ValueError(f"Unexpected CNN input shape: {model.input_shape}")
    features = tf.keras.Model(model.input, model.get_layer("dense_8").output)
    if features.output_shape != (None, 1024):
        raise ValueError(f"Unexpected feature shape: {features.output_shape}")
    features.trainable = False
    return features


def main() -> None:
    """Check actual artifact loading and deterministic, finite inference."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_path", type=Path)
    args = parser.parse_args()
    features = load_feature_extractor(args.model_path)

    import numpy as np
    import tensorflow as tf

    windows = np.random.default_rng(42).normal(
        0, 0.01, size=(2, 8, 100, 1)
    ).astype(np.float32)
    windows[0] = 0
    outputs = features(windows, training=False).numpy()
    repeated = features(windows, training=False).numpy()
    if outputs.shape != (2, 1024) or not np.isfinite(outputs).all():
        raise RuntimeError("CNN returned invalid features for the smoke check.")
    if not np.allclose(outputs, repeated, rtol=1e-6, atol=1e-7):
        raise RuntimeError("CNN inference was not repeatable.")
    if features.trainable_weights:
        raise RuntimeError("Feature extractor still has trainable weights.")

    digest = hashlib.sha256()
    with args.model_path.open("rb") as artifact:
        for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
            digest.update(chunk)
    print(json.dumps({
        "model_path": str(args.model_path.resolve()),
        "sha256": digest.hexdigest(),
        "tensorflow_version": tf.__version__,
        "feature_layer": "dense_8",
        "input_shape": list(features.input_shape),
        "output_shape": list(outputs.shape),
        "trainable_weights": len(features.trainable_weights),
        "finite_and_repeatable": True,
        "scope": "Loading and synthetic inference only; no force accuracy claim.",
    }, indent=2))


if __name__ == "__main__":
    main()
