"""Version-1 Track B handoff. No filtering, scaling, or feature extraction."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import dataclass, replace
import hashlib
import json
import math

import numpy as np


SPLITS = frozenset({"train", "validation", "final_check"})


def preprocessing_id(config: dict) -> str:
    """Hash canonical JSON; matches the existing preprocessing fixture."""
    payload = json.dumps(
        config, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class Block:
    block_id: str
    split: str
    start_s: float
    end_s: float


@dataclass(frozen=True)
class WindowInfo:
    example_id: str
    participant_id: str
    session_id: str
    block_id: str
    split: str
    source_id: str
    start_sample: int
    end_sample: int
    quality_valid: bool
    quality_flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class SessionDataset:
    schema_version: int
    participant_id: str
    session_id: str
    synthetic: bool
    reference_N: float
    zero_offset_N: float
    preprocessing_id: str
    preprocessing_config: dict
    provenance: dict
    blocks: tuple[Block, ...]
    rows: tuple[WindowInfo, ...]
    windows: np.ndarray
    force_N: np.ndarray
    targets_normalized: np.ndarray
    intervals_s: np.ndarray


@dataclass(frozen=True)
class Exclusion:
    row_index: int
    example_id: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class ValidationResult:
    dataset: SessionDataset
    accepted_indices: tuple[int, ...]
    exclusions: tuple[Exclusion, ...]

    def report(self):
        counts = Counter(
            reason for item in self.exclusions for reason in item.reasons
        )
        return {
            "input_rows": len(self.accepted_indices) + len(self.exclusions),
            "accepted_rows": len(self.accepted_indices),
            "excluded_rows": len(self.exclusions),
            "reason_counts": dict(sorted(counts.items())),
            "exclusions": [
                {
                    "row_index": item.row_index,
                    "example_id": item.example_id,
                    "reasons": list(item.reasons),
                }
                for item in self.exclusions
            ],
        }


def validate_dataset(
    data: SessionDataset,
    *,
    expected_participant_id: str,
    expected_session_id: str,
    expected_preprocessing_config: dict,
) -> ValidationResult:
    """Fail on broken contracts; exclude unusable rows with an audit report.

    force_N is the measured window mean BEFORE zero correction.
    target = max(0, force_N - zero_offset_N) / reference_N.
    reference_N is already zero-corrected. Targets are never capped at 1.
    Normalization tolerance: atol=1e-6, rtol=1e-5.
    Timestamp tolerance: 1e-8 seconds for window duration only.

    Provenance requires builder_version, alignment_config, and sources:
    {source_id: {"sha256": "<64 hex characters>", ...}}.
    Every source ID denotes one continuous, immutable source recording.

    Row indices in the report refer to the original input. Retain the input
    alongside this result; excluded raw arrays are not copied into the report.
    """
    require(type(data.schema_version) is int and data.schema_version == 1,
            "Unsupported dataset schema")
    require(nonempty(data.participant_id)
            and data.participant_id == expected_participant_id,
            "Participant identity mismatch")
    require(nonempty(data.session_id)
            and data.session_id == expected_session_id,
            "Session identity mismatch")
    require(type(data.synthetic) is bool, "synthetic must be boolean")
    require(math.isfinite(data.reference_N) and data.reference_N > 0,
            "reference_N must be finite and positive")
    require(math.isfinite(data.zero_offset_N), "zero_offset_N must be finite")

    expected_id = preprocessing_id(expected_preprocessing_config)
    require(data.preprocessing_id == expected_id
            and preprocessing_id(data.preprocessing_config) == expected_id,
            "Preprocessing configuration/ID mismatch")
    config = data.preprocessing_config
    require(config.get("window_samples") == 100
            and config.get("sampling_rate_hz") == 500
            and config.get("timestamp_domain") == "session_relative_seconds"
            and config.get("window_interval") == "[start,end)",
            "Unsupported window or timestamp convention")

    # JSON round-trip checks serializability and snapshots nested metadata.
    provenance = json.loads(json.dumps(data.provenance, allow_nan=False))
    require(nonempty(provenance.get("builder_version")),
            "Missing builder_version")
    require(isinstance(provenance.get("alignment_config"), dict)
            and bool(provenance["alignment_config"]), "Missing alignment_config")
    sources = provenance.get("sources")
    require(isinstance(sources, dict) and bool(sources), "Missing sources")
    for source_id, source in sources.items():
        require(nonempty(source_id) and isinstance(source, dict),
                "Invalid source metadata")
        digest = source.get("sha256")
        require(isinstance(digest, str) and len(digest) == 64
                and all(c in "0123456789abcdefABCDEF" for c in digest),
                "Each source needs a SHA-256 checksum")

    n = len(data.rows)
    require(n > 0, "Dataset has no input examples")
    shapes = (
        ("windows", data.windows, (n, 8, 100, 1)),
        ("force_N", data.force_N, (n,)),
        ("targets_normalized", data.targets_normalized, (n,)),
        ("intervals_s", data.intervals_s, (n, 2)),
    )
    for name, array, shape in shapes:
        require(isinstance(array, np.ndarray) and array.shape == shape,
                f"{name} must have shape {shape}")
        require(np.issubdtype(array.dtype, np.floating),
                f"{name} must use a floating dtype")
    require(data.windows.dtype == np.dtype("float32"),
            "windows must be float32")
    require(data.intervals_s.dtype == np.dtype("float64"),
            "intervals_s must be float64")

    blocks = {}
    for block in data.blocks:
        require(nonempty(block.block_id) and block.block_id not in blocks,
                "Missing or duplicate block ID")
        require(block.split in SPLITS, "Unknown block split")
        require(math.isfinite(block.start_s) and math.isfinite(block.end_s)
                and 0 <= block.start_s < block.end_s,
                "Invalid block interval")
        blocks[block.block_id] = block
    ordered_blocks = sorted(blocks.values(), key=lambda b: b.start_s)
    for left, right in zip(ordered_blocks, ordered_blocks[1:]):
        require(left.end_s <= right.start_s,
                "Block intervals overlap in the same session")

    seen_ids = set()
    for row in data.rows:
        require(nonempty(row.example_id) and row.example_id not in seen_ids,
                "Missing or duplicate example ID")
        seen_ids.add(row.example_id)
        require(row.participant_id == data.participant_id
                and row.session_id == data.session_id,
                "Mixed participant/session identities")
        require(row.block_id in blocks, "Window references unknown block")
        require(row.split == blocks[row.block_id].split,
                "Window split conflicts with whole-block assignment")
        require(row.source_id in sources, "Unknown source recording")
        require(type(row.start_sample) is int and type(row.end_sample) is int
                and row.start_sample >= 0
                and row.end_sample - row.start_sample == 100,
                "Source sample interval must contain exactly 100 samples")
        require(type(row.quality_valid) is bool
                and isinstance(row.quality_flags, tuple)
                and all(nonempty(flag) for flag in row.quality_flags),
                "Invalid quality metadata")
        require(row.quality_valid or bool(row.quality_flags),
                "Invalid quality requires an explicit reason")

    # Independently detect raw-sample reuse across splits, even if timestamps
    # were mislabeled. Same-split overlapping windows remain permitted.
    ends = {}
    for row in sorted(data.rows, key=lambda r: (r.source_id, r.start_sample)):
        source_ends = ends.setdefault(row.source_id, {})
        require(all(end <= row.start_sample
                    for split, end in source_ends.items() if split != row.split),
                "Source samples overlap across splits")
        source_ends[row.split] = max(
            source_ends.get(row.split, 0), row.end_sample
        )

    accepted = []
    exclusions = []
    for index, row in enumerate(data.rows):
        reasons = []
        if not np.isfinite(data.windows[index]).all():
            reasons.append("nonfinite_emg")
        force = float(data.force_N[index])
        target = float(data.targets_normalized[index])
        if not math.isfinite(force):
            reasons.append("nonfinite_force")
        if not math.isfinite(target):
            reasons.append("nonfinite_target")
        if math.isfinite(force) and math.isfinite(target):
            expected = max(0.0, force - data.zero_offset_N) / data.reference_N
            if target < 0 or not math.isclose(
                target, expected, rel_tol=1e-5, abs_tol=1e-6
            ):
                reasons.append("inconsistent_normalized_target")
        start, end = data.intervals_s[index]
        if not (np.isfinite(start) and np.isfinite(end)
                and 0 <= start < end):
            reasons.append("invalid_interval")
        else:
            if not math.isclose(end - start, 0.2, rel_tol=0, abs_tol=1e-8):
                reasons.append("incorrect_window_duration")
            block = blocks[row.block_id]
            if start < block.start_s or end > block.end_s:
                reasons.append("window_outside_block")
        if not row.quality_valid:
            reasons.append("track_b_quality_invalid")
            reasons.extend(f"quality:{flag}" for flag in row.quality_flags)
        if reasons:
            exclusions.append(Exclusion(index, row.example_id, tuple(reasons)))
        else:
            accepted.append(index)

    arrays = {}
    for name, array, _ in shapes:
        snapshot = array[accepted].copy()
        snapshot.setflags(write=False)
        arrays[name] = snapshot
    clean = replace(
        data,
        rows=tuple(data.rows[i] for i in accepted),
        blocks=tuple(data.blocks),
        preprocessing_config=deepcopy(data.preprocessing_config),
        provenance=provenance,
        **arrays,
    )
    return ValidationResult(clean, tuple(accepted), tuple(exclusions))
