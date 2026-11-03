"""Residual-based prediction interval calibration.

Intervals are based on out-of-sample residual quantiles, not on a symmetric
error constant.  The artifact is optional: inference returns P50 only when it
is absent or invalid.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np


CALIBRATION_VERSION = "1.0.0"


def _quantiles(residuals: np.ndarray) -> Dict[str, float]:
    values = np.asarray(residuals, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) < 20:
        raise ValueError("At least 20 finite residuals are required for calibration")
    return {
        "q10_residual_s": round(float(np.quantile(values, 0.10)), 6),
        "q50_residual_s": round(float(np.quantile(values, 0.50)), 6),
        "q90_residual_s": round(float(np.quantile(values, 0.90)), 6),
        "sample_count": int(len(values)),
    }


def load_calibration(path: Path) -> Optional[Dict[str, Any]]:
    """Load and validate a calibration artifact, returning None when invalid."""
    try:
        with path.open("r", encoding="utf-8") as handle:
            artifact = json.load(handle)
        global_q = artifact.get("global_quantiles")
        if artifact.get("calibration_version") != CALIBRATION_VERSION:
            return None
        if not isinstance(global_q, dict) or global_q.get("sample_count", 0) < 20:
            return None
        for key in ("q10_residual_s", "q50_residual_s", "q90_residual_s"):
            if not isinstance(global_q.get(key), (int, float)):
                return None
        if global_q["q10_residual_s"] > global_q["q90_residual_s"]:
            return None
        return artifact
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None


def choose_quantiles(
    artifact: Dict[str, Any],
    *,
    compound: Optional[str] = None,
    circuit: Optional[str] = None,
) -> Dict[str, Any]:
    """Use a sufficiently sampled conditional calibration, else global."""
    candidates = []
    if compound:
        candidates.append(artifact.get("by_compound", {}).get(compound.upper()))
    if circuit:
        candidates.append(artifact.get("by_circuit", {}).get(circuit))
    for candidate in candidates:
        if isinstance(candidate, dict) and candidate.get("sample_count", 0) >= artifact.get("minimum_group_samples", 100):
            return candidate
    return artifact["global_quantiles"]
