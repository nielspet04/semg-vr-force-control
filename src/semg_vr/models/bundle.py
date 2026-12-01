"""Versioned personal models. Load pickle artifacts only from trusted local runs.

Hashes detect corruption, not malicious replacements or authenticity. Estimators
use Python pickle and therefore must never be loaded from an untrusted source.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import pickle
from uuid import UUID, uuid4

import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.utils.validation import check_is_fitted

from semg_vr.calibration.dataset import nonempty, preprocessing_id, require
from semg_vr.models.runtime import COMPATIBILITY_POLICY, check_dependencies
from semg_vr.models.training import TrainingCandidate


SCHEMA_VERSION = 1
INPUT_SHAPE = (8, 100, 1)
FEATURE_COUNT = 1024
NORMALIZATION = "max(0, force_N - zero_offset_N) / reference_N"
PREDICTION_CONVENTION = "zero_corrected_force_N = normalized_prediction * reference_N"


@dataclass(frozen=True)
class ModelBundle:
    mlp: MLPRegressor
    scaler: StandardScaler
    metadata: dict

    @property
    def bundle_id(self) -> str:
        return self.metadata["bundle_id"]


def _json_bytes(value) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _json_copy(value):
    return json.loads(_json_bytes(value))


def _digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def _finite_number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _positive_int(value) -> bool:
    return type(value) is int and value > 0


def _validate_metadata(m: dict) -> None:
    """Validate schema and cross-field provenance before deserializing estimators."""
    require(isinstance(m, dict), "Bundle metadata must be an object")
    require(type(m.get("schema_version")) is int
            and m["schema_version"] == SCHEMA_VERSION, "Unsupported bundle schema")
    required = {
        "bundle_id", "created_utc", "participant_id", "session_id", "synthetic",
        "reference_N", "zero_offset_N", "normalization", "prediction_convention",
        "cnn_sha256", "feature_layer", "input_shape", "feature_count",
        "preprocessing_config", "preprocessing_id", "training_block_ids",
        "validation_block_ids", "reserved_final_check_block_ids", "training_rows",
        "validation_rows", "blocks", "rows", "provenance", "dataset_validation_report",
        "accepted_input_indices", "dependencies", "dependency_policy",
        "validation_metrics", "optimizer_iterations", "converged", "training_warnings",
        "estimator_parameters",
    }
    require(required.issubset(m), "Missing required bundle metadata")
    try:
        require(str(UUID(m["bundle_id"])) == m["bundle_id"], "Invalid bundle ID")
        created = datetime.fromisoformat(m["created_utc"])
        require(created.utcoffset() is not None
                and created.utcoffset().total_seconds() == 0, "Creation time must be UTC")
    except (TypeError, AttributeError) as exc:
        raise ValueError("Invalid bundle identity/time") from exc
    require(nonempty(m["participant_id"]) and nonempty(m["session_id"]),
            "Missing participant/session identity")
    require(type(m["synthetic"]) is bool, "Invalid synthetic designation")
    require(_finite_number(m["reference_N"]) and m["reference_N"] > 0,
            "Invalid reference_N")
    require(_finite_number(m["zero_offset_N"]), "Invalid zero_offset_N")
    require(m["normalization"] == NORMALIZATION
            and m["prediction_convention"] == PREDICTION_CONVENTION,
            "Unsupported force convention")
    require(_sha256(m["cnn_sha256"]), "Invalid CNN checksum")
    require(m["feature_layer"] == "dense_8" and isinstance(m["input_shape"], list)
            and all(type(d) is int for d in m["input_shape"]) and tuple(m["input_shape"]) == INPUT_SHAPE
            and type(m["feature_count"]) is int and m["feature_count"] == FEATURE_COUNT,
            "Unsupported feature layer/dimensions")
    config = m["preprocessing_config"]
    require(isinstance(config, dict) and bool(config), "Missing preprocessing configuration")
    require(m["preprocessing_id"] == preprocessing_id(config), "Preprocessing ID mismatch")
    require(config.get("window_samples") == 100 and config.get("sampling_rate_hz") == 500
            and config.get("timestamp_domain") == "session_relative_seconds"
            and config.get("window_interval") == "[start,end)",
            "Unsupported preprocessing convention")
    require(m["dependency_policy"] == COMPATIBILITY_POLICY, "Unsupported dependency policy")
    check_dependencies(m["dependencies"])

    assignments = {}
    for key, split in (("training_block_ids", "train"),
                       ("validation_block_ids", "validation"),
                       ("reserved_final_check_block_ids", "final_check")):
        ids = m[key]
        require(isinstance(ids, list) and all(nonempty(i) for i in ids)
                and len(set(ids)) == len(ids), "Invalid block IDs")
        require(split == "final_check" or bool(ids), "Missing training/validation blocks")
        for block_id in ids:
            require(block_id not in assignments, "Block assignments overlap across splits")
            assignments[block_id] = split

    require(isinstance(m["blocks"], list) and bool(m["blocks"]), "Missing block provenance")
    blocks = {}
    for b in m["blocks"]:
        require(isinstance(b, dict) and nonempty(b.get("block_id")), "Invalid block provenance")
        bid = b["block_id"]
        require(bid not in blocks and b.get("split") in ("train", "validation", "final_check"),
                "Invalid block provenance")
        require(_finite_number(b.get("start_s")) and _finite_number(b.get("end_s"))
                and 0 <= b["start_s"] < b["end_s"], "Invalid block boundary")
        blocks[bid] = b
    ordered = sorted(blocks.values(), key=lambda b: b["start_s"])
    require(all(a["end_s"] <= b["start_s"] for a, b in zip(ordered, ordered[1:])),
            "Block boundaries overlap")

    provenance = m["provenance"]
    require(isinstance(provenance, dict) and nonempty(provenance.get("builder_version"))
            and isinstance(provenance.get("alignment_config"), dict)
            and bool(provenance["alignment_config"]), "Missing source provenance")
    sources = provenance.get("sources")
    require(isinstance(sources, dict) and bool(sources), "Missing source hashes")
    require(all(nonempty(k) and isinstance(v, dict) and isinstance(v.get("sha256"), str)
                and _sha256(v["sha256"].lower()) for k, v in sources.items()),
            "Invalid source hashes")
    require(isinstance(m["rows"], list) and bool(m["rows"]), "Missing row provenance")
    seen = set()
    row_blocks = set()
    counts = {"train": 0, "validation": 0, "final_check": 0}
    for row in m["rows"]:
        require(isinstance(row, dict) and nonempty(row.get("example_id")), "Invalid row provenance")
        eid, bid = row["example_id"], row.get("block_id")
        require(eid not in seen and isinstance(bid, str) and bid in assignments and bid in blocks,
                "Duplicate row or missing block assignment")
        seen.add(eid)
        row_blocks.add(bid)
        require(row.get("split") == assignments[bid] == blocks[bid]["split"],
                "Row conflicts with whole-block assignment")
        require(row.get("participant_id") == m["participant_id"]
                and row.get("session_id") == m["session_id"], "Mixed row identities")
        require(isinstance(row.get("source_id"), str) and row["source_id"] in sources,
                "Missing row source")
        require(type(row.get("start_sample")) is int and type(row.get("end_sample")) is int
                and row["start_sample"] >= 0
                and row["end_sample"] - row["start_sample"] == 100, "Invalid source sample range")
        require(_finite_number(row.get("start_s")) and _finite_number(row.get("end_s"))
                and blocks[bid]["start_s"] <= row["start_s"] < row["end_s"] <= blocks[bid]["end_s"]
                and math.isclose(row["end_s"] - row["start_s"], 0.2, rel_tol=0, abs_tol=1e-8),
                "Invalid row interval")
        require(row.get("quality_valid") is True
                and isinstance(row.get("quality_flags"), list)
                and all(nonempty(f) for f in row["quality_flags"]), "Invalid row quality")
        counts[row["split"]] += 1
    require(row_blocks == set(assignments), "Block ID lists disagree with accepted rows")
    ends = {}
    for row in sorted(m["rows"], key=lambda r: (r["source_id"], r["start_sample"])):
        prior = ends.setdefault(row["source_id"], {})
        require(all(end <= row["start_sample"] for split, end in prior.items()
                    if split != row["split"]), "Source samples overlap across splits")
        prior[row["split"]] = max(prior.get(row["split"], 0), row["end_sample"])
    require(_positive_int(m["training_rows"]) and m["training_rows"] == counts["train"]
            and _positive_int(m["validation_rows"])
            and m["validation_rows"] == counts["validation"], "Inconsistent split row counts")

    report = m["dataset_validation_report"]
    require(isinstance(report, dict), "Missing exclusion report")
    accepted = m["accepted_input_indices"]
    require(isinstance(accepted, list) and len(accepted) == len(seen)
            and all(type(i) is int and i >= 0 for i in accepted)
            and accepted == sorted(set(accepted)), "Invalid accepted row indices")
    exclusions = report.get("exclusions")
    require(isinstance(exclusions, list)
            and report.get("accepted_rows") == len(seen)
            and report.get("excluded_rows") == len(exclusions)
            and report.get("input_rows") == len(seen) + len(exclusions), "Invalid exclusion report counts")
    excluded_indices = []
    reasons = {}
    for item in exclusions:
        require(isinstance(item, dict) and type(item.get("row_index")) is int
                and nonempty(item.get("example_id")) and isinstance(item.get("reasons"), list)
                and bool(item["reasons"]) and all(nonempty(r) for r in item["reasons"]),
                "Invalid exclusion report entry")
        excluded_indices.append(item["row_index"])
        for reason in item["reasons"]:
            reasons[reason] = reasons.get(reason, 0) + 1
    require(sorted(accepted + excluded_indices) == list(range(report["input_rows"]))
            and report.get("reason_counts") == reasons, "Inconsistent exclusions/accepted indices")
    metrics = m["validation_metrics"]
    require(isinstance(metrics, dict) and metrics.get("count") == counts["validation"],
            "Invalid validation metrics/count")
    for key in ("mae_pp", "rmse_pp", "bias_pp", "mae_N", "rmse_N", "bias_N"):
        require(_finite_number(metrics.get(key)), f"Invalid validation metric: {key}")
    require(_positive_int(m["optimizer_iterations"]) and type(m["converged"]) is bool
            and isinstance(m["training_warnings"], list), "Invalid convergence metadata")
    for item in m["training_warnings"]:
        require(isinstance(item, dict) and nonempty(item.get("category"))
                and nonempty(item.get("message")), "Invalid training warning")
    require(m["converged"] == (not any(w["category"] == "ConvergenceWarning"
                                       for w in m["training_warnings"])),
            "Inconsistent convergence metadata")
    require(isinstance(m["estimator_parameters"], dict), "Missing estimator parameters")
    _json_bytes(m)  # Reject non-JSON values and all nonfinite metadata, including nested metrics.


def validate_bundle(bundle: ModelBundle) -> None:
    """Check metadata, fitted state, dimensions, parameters and finite weights."""
    require(isinstance(bundle, ModelBundle), "Expected a ModelBundle")
    m = bundle.metadata
    try:
        _validate_metadata(m)
        mlp, scaler = bundle.mlp, bundle.scaler
        require(type(mlp) is MLPRegressor and type(scaler) is StandardScaler,
                "Unexpected estimator types")
        check_is_fitted(mlp)
        check_is_fitted(scaler)
        parameters = {"mlp": mlp.get_params(), "scaler": scaler.get_params()}
        require(_json_copy(parameters) == m["estimator_parameters"], "Estimator parameter mismatch")
        require(mlp.hidden_layer_sizes == (32, 16) and mlp.activation == "tanh"
                and mlp.solver == "lbfgs" and mlp.alpha == 0.01
                and mlp.max_iter == 5000 and mlp.random_state == 42,
                "Unsupported MLP settings")
        require(mlp.n_features_in_ == scaler.n_features_in_ == FEATURE_COUNT
                and mlp.n_outputs_ == 1 and mlp.n_layers_ == 4
                and mlp.out_activation_ == "identity", "Estimator dimension mismatch")
        dims = (FEATURE_COUNT, 32, 16, 1)
        require(len(mlp.coefs_) == len(mlp.intercepts_) == 3, "Invalid MLP layer count")
        for i, (weights, bias) in enumerate(zip(mlp.coefs_, mlp.intercepts_)):
            require(weights.shape == (dims[i], dims[i + 1]) and bias.shape == (dims[i + 1],)
                    and np.isfinite(weights).all() and np.isfinite(bias).all(), "Invalid MLP weights")
        require(scaler.with_mean is True and scaler.with_std is True, "Unsupported scaler settings")
        for name in ("mean_", "var_", "scale_"):
            values = getattr(scaler, name)
            require(values.shape == (FEATURE_COUNT,) and np.isfinite(values).all(), "Invalid scaler state")
        require(np.all(scaler.var_ >= 0) and np.all(scaler.scale_ > 0), "Invalid scaler variance/scale")
        # StandardScaler uses scale=1 for constant or numerically near-constant features.
        bound = np.finfo(np.float64).eps
        n = m["training_rows"]
        constant = scaler.var_ <= n * bound * scaler.var_ + (n * scaler.mean_ * bound) ** 2
        expected_scale = np.sqrt(scaler.var_)
        expected_scale[constant] = 1.0
        require(np.allclose(scaler.scale_, expected_scale, rtol=1e-12, atol=1e-14),
                "Scaler variance/scale mismatch")
        require(np.ndim(scaler.n_samples_seen_) == 0 and scaler.n_samples_seen_ == n,
                "Scaler training-row count mismatch")
        require(mlp.n_iter_ == m["optimizer_iterations"], "Optimizer iteration mismatch")
    except (KeyError, TypeError, AttributeError, IndexError, OverflowError) as exc:
        raise ValueError("Malformed bundle metadata or estimator state") from exc


def create_bundle(candidate: TrainingCandidate) -> ModelBundle:
    """Snapshot a fitted candidate; never fit, score or inspect final-check labels."""
    if not isinstance(candidate, TrainingCandidate):
        raise TypeError("Expected a TrainingCandidate")
    metadata = _json_copy(candidate.metadata)
    metadata.update({
        "schema_version": SCHEMA_VERSION,
        "bundle_id": str(uuid4()),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_shape": list(INPUT_SHAPE),
        "feature_count": FEATURE_COUNT,
        "prediction_convention": PREDICTION_CONVENTION,
        "dependency_policy": COMPATIBILITY_POLICY,
        "validation_metrics": _json_copy(candidate.validation_metrics),
        "estimator_parameters": _json_copy({
            "mlp": candidate.mlp.get_params(), "scaler": candidate.scaler.get_params(),
        }),
    })
    bundle = ModelBundle(deepcopy(candidate.mlp), deepcopy(candidate.scaler), metadata)
    validate_bundle(bundle)
    return bundle


def _write_new(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def save_bundle(bundle: ModelBundle, root: str | Path = "results/model-bundles") -> Path:
    """Create root/<UUID> once. Failed writes leave an explicitly incomplete run.

    COMPLETE is published last, atomically, after fsync of the payloads. Readers
    reject missing/mismatched completion markers. A failed directory is retained
    for inspection and never reused. Use create_bundle() for a fresh attempt.
    Keep root in ignored/private storage; the default is ignored by this repo.
    """
    bundle = deepcopy(bundle)
    validate_bundle(bundle)
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    target = root / bundle.bundle_id
    target.mkdir(exist_ok=False)
    _write_new(target / "INCOMPLETE", b"Do not load: bundle write has not completed.\n")
    estimators = pickle.dumps({"mlp": bundle.mlp, "scaler": bundle.scaler}, protocol=5)
    manifest = _json_bytes({
        "metadata": bundle.metadata,
        "estimators": {"file": "estimators.pkl", "sha256": _digest(estimators)},
    })
    _write_new(target / "estimators.pkl", estimators)
    _write_new(target / "manifest.json", manifest)
    _write_new(target / "COMPLETE.pending", _json_bytes({"manifest_sha256": _digest(manifest)}))
    (target / "INCOMPLETE").unlink()
    (target / "COMPLETE.pending").replace(target / "COMPLETE")
    return target


def _read_json(payload: bytes):
    def invalid(value):
        raise ValueError(f"Nonfinite JSON value: {value}")
    try:
        return json.loads(payload, parse_constant=invalid)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Malformed bundle JSON") from exc


def load_bundle(directory: str | Path) -> ModelBundle:
    """Load a trusted local pickle after checking completion, hashes and versions."""
    directory = Path(directory)
    require(not (directory / "INCOMPLETE").exists()
            and (directory / "COMPLETE").is_file(), "Incomplete model bundle")
    try:
        complete = _read_json((directory / "COMPLETE").read_bytes())
        manifest_bytes = (directory / "manifest.json").read_bytes()
        require(isinstance(complete, dict)
                and complete.get("manifest_sha256") == _digest(manifest_bytes), "Manifest checksum mismatch")
        manifest = _read_json(manifest_bytes)
        require(isinstance(manifest, dict) and set(manifest) == {"metadata", "estimators"},
                "Malformed bundle manifest")
        # Validate all metadata and dependencies before any pickle deserialization.
        _validate_metadata(manifest["metadata"])
        entry = manifest["estimators"]
        require(isinstance(entry, dict) and entry.get("file") == "estimators.pkl"
                and _sha256(entry.get("sha256")), "Invalid estimator manifest")
        payload = (directory / "estimators.pkl").read_bytes()
        require(_digest(payload) == entry["sha256"], "Estimator checksum mismatch")
        estimators = pickle.loads(payload)
        require(isinstance(estimators, dict) and set(estimators) == {"mlp", "scaler"},
                "Malformed estimator payload")
        bundle = ModelBundle(estimators["mlp"], estimators["scaler"], manifest["metadata"])
        validate_bundle(bundle)
        return bundle
    except (OSError, KeyError, TypeError, AttributeError, IndexError, OverflowError,
            pickle.UnpicklingError, EOFError) as exc:
        raise ValueError("Unreadable or malformed model bundle") from exc
