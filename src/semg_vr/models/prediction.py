"""Label-free inference with the frozen CNN and a saved personal calibration."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from semg_vr.calibration.dataset import preprocessing_id
from semg_vr.models.bundle import ModelBundle, validate_bundle
from semg_vr.models.feature_extraction import file_sha256
from semg_vr.models.frozen_cnn import load_feature_extractor


@dataclass(frozen=True)
class ForcePrediction:
    normalized_force: np.ndarray
    zero_corrected_force_N: np.ndarray
    bundle_id: str
    participant_id: str


class ForcePredictor:
    """No fitting, normalization changes, clipping, or label-dependent operations.

    The caller must pass the actual preprocessing configuration with every batch.
    Configuration checks cannot establish whether the upstream signal was really
    processed as declared; Track B owns that processing and quality gate.
    """

    def __init__(self, bundle: ModelBundle, cnn_path: str | Path, *,
                 expected_participant_id: str):
        self._bundle = deepcopy(bundle)
        validate_bundle(self._bundle)
        m = self._bundle.metadata
        if m["participant_id"] != expected_participant_id:
            raise ValueError("Participant identity mismatch")
        self._cnn_path = Path(cnn_path)
        self._check_cnn_file()
        self._extractor = load_feature_extractor(self._cnn_path)
        self._check_extractor()
        self._check_cnn_file()

    def _check_cnn_file(self):
        if file_sha256(self._cnn_path) != self._bundle.metadata["cnn_sha256"]:
            raise ValueError("CNN checksum mismatch")

    def _check_extractor(self):
        model = self._extractor
        if model.input_shape != (None, 8, 100, 1) or model.output_shape != (None, 1024):
            raise ValueError("CNN input/feature shape mismatch")
        if model.layers[-1].name != self._bundle.metadata["feature_layer"]:
            raise ValueError("CNN feature layer mismatch")
        if model.trainable or model.trainable_weights:
            raise ValueError("CNN feature extractor must be fully frozen")

    def predict(self, windows: np.ndarray, *, preprocessing_config: dict,
                batch_size: int = 64) -> ForcePrediction:
        m = self._bundle.metadata
        if not isinstance(preprocessing_config, dict):
            raise ValueError("Preprocessing configuration must be a dict")
        if preprocessing_id(preprocessing_config) != m["preprocessing_id"]:
            raise ValueError("Preprocessing configuration mismatch")
        if type(batch_size) is not int or batch_size <= 0:
            raise ValueError("batch_size must be a positive integer")
        if (not isinstance(windows, np.ndarray) or windows.ndim != 4
                or windows.shape[0] == 0 or windows.shape[1:] != (8, 100, 1)
                or windows.dtype != np.dtype("float32") or not np.isfinite(windows).all()):
            raise ValueError("Windows must be finite float32 with nonempty shape (N,8,100,1)")
        self._check_cnn_file()
        self._check_extractor()
        # Snapshot caller-owned input before extracting features.
        windows = windows.copy()
        predictions = np.empty(len(windows), dtype=np.float64)
        for start in range(0, len(windows), batch_size):
            stop = min(start + batch_size, len(windows))
            features = np.asarray(self._extractor(windows[start:stop], training=False), dtype=np.float32)
            if features.shape != (stop - start, 1024) or not np.isfinite(features).all():
                raise ValueError("CNN returned invalid features")
            with threadpool_limits(limits=1):
                scaled = self._bundle.scaler.transform(features.astype(np.float64))
                predicted = np.asarray(self._bundle.mlp.predict(scaled), dtype=np.float64)
            if predicted.shape != (stop - start,) or not np.isfinite(predicted).all():
                raise ValueError("MLP returned invalid predictions")
            predictions[start:stop] = predicted
        self._check_cnn_file()
        with np.errstate(over="ignore", invalid="ignore"):
            force = predictions * m["reference_N"]
        if not np.isfinite(force).all():
            raise ValueError("Nonfinite predicted force in N")
        predictions.setflags(write=False)
        force.setflags(write=False)
        return ForcePrediction(predictions, force, m["bundle_id"], m["participant_id"])
