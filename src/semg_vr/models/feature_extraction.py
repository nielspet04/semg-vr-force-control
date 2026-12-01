# Create:
# C:\Users\Emiel\Documents\MasterThesis\semg-vr-force-control\src\semg_vr\models\feature_extraction.py

"""Frozen CNN features only: no scaling, fitting, or force prediction."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path

import numpy as np

from semg_vr.calibration.dataset import (
    SessionDataset,
    ValidationResult,
    preprocessing_id,
)
from semg_vr.models.frozen_cnn import load_feature_extractor


FEATURE_LAYER = "dense_8"
FEATURE_COUNT = 1024


@dataclass(frozen=True)
class FeatureDataset:
    features: np.ndarray
    dataset: SessionDataset
    accepted_indices: tuple[int, ...]
    validation_report: dict
    cnn_sha256: str
    feature_layer: str = FEATURE_LAYER


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_features(
    validated: ValidationResult,
    model_path: str | Path,
    *,
    expected_preprocessing_id: str,
    batch_size: int = 64,
) -> FeatureDataset:
    """Extract unscaled float32 features while preserving validated row order.

    expected_preprocessing_id must come from Track A's approved configuration,
    independently of the incoming dataset.

    Calls the existing frozen dense_8 extractor with training=False.
    No scaler, regressor, split reassignment, or label normalization is applied.
    Final-check rows may be transformed, but remain marked final_check.

    An invalid CNN output aborts extraction with the affected example IDs;
    rows are never silently dropped.
    """
    if not isinstance(validated, ValidationResult):
        raise TypeError("Pass the ValidationResult returned by validate_dataset")
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer")

    data = validated.dataset
    if (
        data.preprocessing_id != expected_preprocessing_id
        or preprocessing_id(data.preprocessing_config) != expected_preprocessing_id
    ):
        raise ValueError("Preprocessing configuration/ID mismatch")

    n = len(data.rows)
    if n == 0:
        raise ValueError("No accepted windows remain for feature extraction")
    if len(validated.accepted_indices) != n:
        raise ValueError("Accepted indices do not match dataset rows")
    if (
        data.windows.shape != (n, 8, 100, 1)
        or data.windows.dtype != np.dtype("float32")
        or not np.isfinite(data.windows).all()
    ):
        raise ValueError("Validated windows have been modified or are invalid")

    model_path = Path(model_path)
    checksum = file_sha256(model_path)
    extractor = load_feature_extractor(model_path)
    if extractor.trainable or extractor.trainable_weights:
        raise RuntimeError("CNN feature extractor must be fully frozen")

    features = np.empty((n, FEATURE_COUNT), dtype=np.float32)
    for start in range(0, n, batch_size):
        end = min(start + batch_size, n)
        output = np.asarray(
            extractor(data.windows[start:end], training=False),
            dtype=np.float32,
        )
        if output.shape != (end - start, FEATURE_COUNT):
            raise RuntimeError(
                f"Unexpected CNN feature shape for rows [{start},{end}): "
                f"{output.shape}"
            )
        invalid = ~np.isfinite(output).all(axis=1)
        if invalid.any():
            ids = [
                data.rows[start + offset].example_id
                for offset in np.flatnonzero(invalid)
            ]
            raise RuntimeError(f"Nonfinite CNN features for examples: {ids}")
        features[start:end] = output

    if file_sha256(model_path) != checksum:
        raise RuntimeError("CNN artifact changed during feature extraction")

    features.setflags(write=False)
    return FeatureDataset(
        features=features,
        dataset=data,
        accepted_indices=validated.accepted_indices,
        validation_report=validated.report(),
        cnn_sha256=checksum,
    )
