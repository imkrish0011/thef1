"""Create and assess residual-based lap-time prediction intervals.

The deployed model is not refit here.  Residuals are collected on the
chronological 2024 validation partition and assessed on untouched 2025 data.
The artifact records that 2024 was also used for model selection, so the
calibration limitation remains explicit rather than hidden.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import MODELS_DIR, PROCESSED_DIR
from ml.src.f1_strategy.features.builder import FEATURE_COLUMNS, FeatureBuilder
from ml.src.f1_strategy.models.calibration import CALIBRATION_VERSION, _quantiles
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel


def grouped_quantiles(frame: pd.DataFrame, group: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if group not in frame:
        return result
    for key, subset in frame.groupby(group):
        try:
            result[str(key)] = _quantiles(subset["residual_s"].to_numpy())
        except ValueError:
            continue
    return result


def coverage(frame: pd.DataFrame, q: dict[str, float]) -> dict[str, Any]:
    lower = frame["prediction_s"] + q["q10_residual_s"]
    upper = frame["prediction_s"] + q["q90_residual_s"]
    inside = (frame["actual_s"] >= lower) & (frame["actual_s"] <= upper)
    return {
        "sample_count": int(len(frame)),
        "coverage_pct": round(float(inside.mean() * 100.0), 3) if len(frame) else None,
        "mean_interval_width_s": round(float(q["q90_residual_s"] - q["q10_residual_s"]), 4),
    }


def main() -> None:
    data_path = PROCESSED_DIR / "all_authentic_races_cleaned.parquet"
    df = pd.read_parquet(data_path)
    clean = df[df["is_clean_green_lap"] == True].copy()
    model = LapTimeModel()
    if not model.is_fitted:
        raise RuntimeError(f"Lap model is unavailable: {model.load_error}")

    builder = FeatureBuilder()
    calibration_df = clean[clean["season"] == 2024].copy()
    assessment_df = clean[clean["season"] == 2025].copy()

    def prediction_frame(partition: pd.DataFrame) -> pd.DataFrame:
        X, y = builder.prepare_dataset(partition, filter_clean_laps=False)
        predictions = model.model.predict(X[FEATURE_COLUMNS])
        output = partition.loc[X.index].copy()
        output["actual_s"] = y.to_numpy()
        output["prediction_s"] = predictions
        output["residual_s"] = predictions - y.to_numpy()
        return output

    calibration = prediction_frame(calibration_df)
    assessment = prediction_frame(assessment_df)
    global_quantiles = _quantiles(calibration["residual_s"].to_numpy())
    by_compound = grouped_quantiles(calibration, "compound")
    by_circuit = grouped_quantiles(calibration, "event_name")

    artifact = {
        "calibration_version": CALIBRATION_VERSION,
        "model_version": model.metadata.get("version"),
        "model_artifact": "lap_time_model.joblib",
        "interval": "P10/P50/P90 empirical residual quantiles",
        "target_coverage_pct": 80.0,
        "minimum_group_samples": 100,
        "calibration_partition": "validation_2024",
        "assessment_partition": "held_out_test_2025",
        "selection_dependency": "2024 was also the declared champion-selection partition; a dedicated calibration partition was not available in the existing training protocol.",
        "global_quantiles": global_quantiles,
        "by_compound": by_compound,
        "by_circuit": by_circuit,
        "assessment": {
            "overall": coverage(assessment, global_quantiles),
            "by_compound": {
                key: coverage(assessment[assessment["compound"].astype(str).str.upper() == key], value)
                for key, value in by_compound.items()
            },
            "by_circuit": {
                key: coverage(assessment[assessment["event_name"].astype(str) == key], value)
                for key, value in by_circuit.items()
            },
            "by_absolute_error_range": {
                "0_to_1s": coverage(assessment[np.abs(assessment["residual_s"]) <= 1.0], global_quantiles),
                "1_to_3s": coverage(assessment[(np.abs(assessment["residual_s"]) > 1.0) & (np.abs(assessment["residual_s"]) <= 3.0)], global_quantiles),
                "over_3s": coverage(assessment[np.abs(assessment["residual_s"]) > 3.0], global_quantiles),
            },
        },
    }
    output = MODELS_DIR / "lap_time_calibration.json"
    with output.open("w", encoding="utf-8") as handle:
        json.dump(artifact, handle, indent=2)
    print(f"Wrote {output}")
    print(json.dumps(artifact["assessment"]["overall"], indent=2))


if __name__ == "__main__":
    main()
