"""Participant-specific regression using existing whole-block assignments."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from semg_vr.calibration.dataset import validate_dataset
from semg_vr.models.feature_extraction import FeatureDataset
from semg_vr.models.runtime import dependency_versions


@dataclass(frozen=True)
class TrainingCandidate:
    mlp: MLPRegressor
    scaler: StandardScaler
    validation_metrics: dict
    metadata: dict


def force_metrics(
    actual,
    predicted,
    reference_N: float,
    *,
    r2_min_std: float = 0.01,
) -> dict:
    """Errors against supplied normalized measured-force targets.

    Positive bias means overprediction.

    N values refer to zero-corrected, nonnegative force:
        normalized_target * reference_N
    The zero offset is not added to errors.

    Report R² only with at least two examples and target standard deviation
    >= r2_min_std. The default threshold is one percentage point of reference.
    This is an explicit reporting policy, not a significance test.

    Force ranges use actual normalized targets and [lower, upper) intervals.
    Neither predictions nor labels are clipped to [0, 1].
    """
    actual = np.asarray(actual, dtype=np.float64)
    predicted = np.asarray(predicted, dtype=np.float64)

    if (
        actual.ndim != 1
        or actual.size == 0
        or predicted.shape != actual.shape
        or not np.isfinite(actual).all()
        or not np.isfinite(predicted).all()
        or np.any(actual < 0)
    ):
        raise ValueError("Metrics require aligned, finite, nonnegative targets")
    if not np.isfinite(reference_N) or reference_N <= 0:
        raise ValueError("reference_N must be finite and positive")
    if not np.isfinite(r2_min_std) or r2_min_std <= 0:
        raise ValueError("r2_min_std must be finite and positive")

    def summarize(mask):
        count = int(mask.sum())
        if count == 0:
            return {
                "count": 0,
                "mae_pp": None,
                "rmse_pp": None,
                "bias_pp": None,
                "mae_N": None,
                "rmse_N": None,
                "bias_N": None,
            }
        error = predicted[mask] - actual[mask]
        mae = float(np.mean(np.abs(error)))
        rmse = float(np.sqrt(np.mean(error**2)))
        bias = float(np.mean(error))
        return {
            "count": count,
            "mae_pp": 100.0 * mae,
            "rmse_pp": 100.0 * rmse,
            "bias_pp": 100.0 * bias,
            "mae_N": reference_N * mae,
            "rmse_N": reference_N * rmse,
            "bias_N": reference_N * bias,
        }

    result = summarize(np.ones(actual.size, dtype=bool))
    std = float(np.std(actual))
    meaningful = actual.size >= 2 and std >= r2_min_std

    if meaningful:
        residual = predicted - actual
        total = np.sum((actual - actual.mean()) ** 2)
        result["r2"] = float(1.0 - np.sum(residual**2) / total)
        result["r2_omission_reason"] = None
    else:
        result["r2"] = None
        result["r2_omission_reason"] = (
            "Insufficient examples or target variation below reporting threshold"
        )

    result["target_std_pp"] = 100.0 * std
    result["r2_min_std_pp"] = 100.0 * r2_min_std
    result["bias_convention"] = "prediction_minus_target"
    result["force_convention"] = (
        "zero-corrected nonnegative measured force; "
        "N errors equal normalized errors times reference_N"
    )

    ranges = (
        ("0_to_10_percent", 0.0, 0.1),
        ("10_to_30_percent", 0.1, 0.3),
        ("30_to_60_percent", 0.3, 0.6),
        ("60_to_100_percent", 0.6, 1.0),
        ("100_percent_and_above", 1.0, None),
    )
    result["force_ranges"] = {}
    for name, lower, upper in ranges:
        mask = actual >= lower
        if upper is not None:
            mask &= actual < upper
        result["force_ranges"][name] = {
            "lower_normalized": lower,
            "upper_normalized": upper,
            **summarize(mask),
        }

    return result


def train_candidate(
    feature_data: FeatureDataset,
    *,
    expected_participant_id: str,
) -> TrainingCandidate:
    """Fit only training blocks; score only validation blocks.

    Final-check features and labels are never passed to fit(), transform(),
    predict(), or validation metric calculation.

    Dataset integrity is checked again to detect modified metadata or labels.
    No random splitting, label renormalization, clipping, or CNN training.
    """
    if not isinstance(feature_data, FeatureDataset):
        raise TypeError("Pass FeatureDataset returned by extract_features")

    data = feature_data.dataset
    features = np.asarray(feature_data.features)
    n = len(data.rows)

    if (
        features.shape != (n, 1024)
        or features.dtype.kind != "f"
        or not np.isfinite(features).all()
        or len(feature_data.accepted_indices) != n
    ):
        raise ValueError("Invalid features or row alignment")
    if feature_data.feature_layer != "dense_8":
        raise ValueError("Expected dense_8 features")
    digest = feature_data.cnn_sha256
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(c not in "0123456789abcdefABCDEF" for c in digest)
    ):
        raise ValueError("Missing or invalid CNN checksum")

    checked = validate_dataset(
        data,
        expected_participant_id=expected_participant_id,
        expected_session_id=data.session_id,
        expected_preprocessing_config=data.preprocessing_config,
    )
    if checked.exclusions:
        raise ValueError(
            "Feature dataset contains invalid examples; "
            "validate and extract features again"
        )

    splits = np.array([row.split for row in data.rows])
    train = splits == "train"
    validation = splits == "validation"

    if not train.any() or not validation.any():
        raise ValueError("Separate training and validation blocks are required")

    # Convert only the selected splits. Final-check rows are not transformed.
    X_train = features[train].astype(np.float64)
    X_validation = features[validation].astype(np.float64)
    y_train = data.targets_normalized[train].astype(np.float64)
    y_validation = data.targets_normalized[validation].astype(np.float64)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_validation_scaled = scaler.transform(X_validation)

    mlp = MLPRegressor(
        hidden_layer_sizes=(32, 16),
        activation="tanh",
        solver="lbfgs",
        alpha=0.01,
        max_iter=5000,
        random_state=42,
    )

    # Limit numerical-library threads for reproducible synthetic checks and
    # to avoid excessive threading overhead for this small MLP.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        with threadpool_limits(limits=1):
            mlp.fit(X_train_scaled, y_train)
            predicted = mlp.predict(X_validation_scaled)

    metrics = force_metrics(
        y_validation,
        predicted,
        reference_N=data.reference_N,
    )

    def block_ids(split):
        return sorted({
            row.block_id for row in data.rows if row.split == split
        })

    metadata = {
        "participant_id": data.participant_id,
        "session_id": data.session_id,
        "synthetic": data.synthetic,
        "reference_N": data.reference_N,
        "zero_offset_N": data.zero_offset_N,
        "normalization": "max(0, force_N - zero_offset_N) / reference_N",
        "cnn_sha256": feature_data.cnn_sha256,
        "feature_layer": feature_data.feature_layer,
        "preprocessing_id": data.preprocessing_id,
        "preprocessing_config": deepcopy(data.preprocessing_config),
        "training_block_ids": block_ids("train"),
        "validation_block_ids": block_ids("validation"),
        "reserved_final_check_block_ids": block_ids("final_check"),
        "training_rows": int(train.sum()),
        "validation_rows": int(validation.sum()),
        "provenance": deepcopy(data.provenance),
        "dataset_validation_report": deepcopy(feature_data.validation_report),
        "accepted_input_indices": list(feature_data.accepted_indices),
        "blocks": [asdict(block) for block in data.blocks],
        "rows": [
            {
                **asdict(row),
                "start_s": float(interval[0]),
                "end_s": float(interval[1]),
            }
            for row, interval in zip(data.rows, data.intervals_s)
        ],
        "optimizer_iterations": int(mlp.n_iter_),
        "converged": not any(
            issubclass(item.category, ConvergenceWarning) for item in caught
        ),
        "training_warnings": [
            {
                "category": item.category.__name__,
                "message": str(item.message),
            }
            for item in caught
        ],
        "dependencies": dependency_versions(),
    }

    return TrainingCandidate(mlp, scaler, metrics, metadata)
