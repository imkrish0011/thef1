"""Authoritative Model Training Entry Point for F1 Strategy AI.
Trains Lap-Time Predictor (HistGradientBoosting Champion), Tyre Degradation Model,
and Calibrates Pit-Loss Model using strict event-grouped chronological partitions:
- Train: 2021–2023 (Feature mappings and preprocessing fitted exclusively here)
- Validation: 2024 (Hyperparameter tuning and check)
- Held-Out Test: 2025 (Final untouched benchmark)
- Forward Test: 2026 (Forward evaluation reported separately)
"""
import sys
import json
import logging
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import PROCESSED_DIR, MODELS_DIR, FEATURES_DIR
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel
from ml.src.f1_strategy.models.registry import default_registry

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("TrainAuthoritative")


def write_authoritative_training_summary(
    lap_meta: dict,
    deg_meta: dict,
    pit_meta: dict,
    dataset_path: Path,
) -> Path:
    """Generate the compatibility summary from the authoritative artifacts."""
    summary = {
        "status": "ready",
        "generated_by": "scripts/train_models.py",
        "dataset_file": str(dataset_path.relative_to(ROOT_DIR)),
        "dataset_records": None,
        "chronological_partitions": {
            "train_2021_2023": lap_meta.get("train_metrics", {}).get("samples"),
            "validation_2024": lap_meta.get("validation_2024_metrics", {}).get("samples"),
            "held_out_test_2025": lap_meta.get("held_out_test_2025_metrics", {}).get("samples"),
            "forward_test_2026": lap_meta.get("forward_test_2026_metrics", {}).get("samples"),
        },
        "models": {
            "lap_time_model": lap_meta,
            "degradation_model": deg_meta,
            "pit_loss_model": pit_meta,
        },
    }
    try:
        import pandas as pd
        summary["dataset_records"] = int(len(pd.read_parquet(dataset_path, columns=["season"])))
    except Exception:
        summary["dataset_records"] = None
    output = MODELS_DIR / "training_summary.json"
    with output.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    return output


def run_training():
    logger.info("================================================================================")
    logger.info("   F1 STRATEGY AI — AUTHORITATIVE MODEL TRAINING PIPELINE                       ")
    logger.info("================================================================================")

    # 1. Load authentic cleaned dataset
    authentic_file = PROCESSED_DIR / "all_authentic_races_cleaned.parquet"
    if not authentic_file.exists():
        fallback_file = PROCESSED_DIR / "all_races_cleaned.parquet"
        if fallback_file.exists():
            authentic_file = fallback_file
        else:
            logger.error(f"FATAL: Authentic dataset not found in {PROCESSED_DIR}!")
            sys.exit(1)

    df = pd.read_parquet(authentic_file)
    logger.info(f"Loaded {len(df):,} authentic lap timing records from {authentic_file.name}")

    # 2. Train Model A: Lap Time Predictor (HistGradientBoosting Champion)
    logger.info("\n--- 1/3: Training Model A (HistGradientBoosting Champion) ---")
    lap_model = LapTimeModel()
    train_meta = lap_model.train(
        df,
        train_seasons=[2021, 2022, 2023],
        val_season=2024,
        test_season=2025,
        forward_season=2026
    )

    val_res = train_meta.get("validation_2024_metrics", {})
    test_res = train_meta.get("held_out_test_2025_metrics", {})
    fwd_res = train_meta.get("forward_test_2026_metrics", {})

    logger.info(f"Train metrics: {train_meta.get('train_metrics')}")
    logger.info(f"Validation 2024: {val_res}")
    logger.info(f"Held-Out 2025 Test: {test_res}")
    logger.info(f"Forward 2026 Test: {fwd_res}")

    # 3. Train Model B: Tyre Degradation Estimator
    logger.info("\n--- 2/3: Training Model B (Tyre Degradation Curves) ---")
    deg_model = TyreDegradationModel()
    deg_meta = deg_model.fit_from_laps(df)
    logger.info(f"Fitted degradation curves on authentic stints: {deg_meta.get('total_authentic_stints', 0)} stints")

    # 4. Calibrate Model C: Pit Stop Loss
    logger.info("\n--- 3/3: Calibrating Model C (Pit-Stop Loss Dynamics) ---")
    pit_model = PitLossModel()
    pit_meta = pit_model.calibrate_from_dataframe(df)
    logger.info(f"Calibrated pit losses across {pit_meta.get('total_clean_pit_stops_analyzed', 0)} clean stops")

    # 5. Export Updated Model Registry
    logger.info("\n--- Updating Authoritative Model Registry ---")
    registry_file = MODELS_DIR / "model_registry.json"
    registry_data = default_registry.export_registry()
    val_dict = registry_data.setdefault("validation_results", {})
    if isinstance(test_res, dict) and "mae_s" in test_res:
        val_dict["held_out_test_2025"] = test_res
    if isinstance(val_res, dict) and "mae_s" in val_res:
        val_dict["validation_2024"] = val_res
    if isinstance(fwd_res, dict) and "mae_s" in fwd_res:
        val_dict["forward_test_2026"] = fwd_res

    with open(registry_file, "w", encoding="utf-8") as f:
        json.dump(registry_data, f, indent=2)

    summary_path = write_authoritative_training_summary(train_meta, deg_meta, pit_meta, authentic_file)
    logger.info(f"Generated authoritative training summary: {summary_path}")

    logger.info("=== Authoritative Training & Registration Complete ===")
    return train_meta


if __name__ == "__main__":
    run_training()
