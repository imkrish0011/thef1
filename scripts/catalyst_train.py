"""Zoho Catalyst & Local Machine Learning Training Pipeline for F1 Pit Strategy AI.
Trains Lap-Time Model, Tyre Degradation Model, and Pit Loss Model on high-volume historical data.
Compatible with local execution and Zoho Catalyst AppSail / Catalyst Jobs.
"""
import os
import sys
import json
import logging
from pathlib import Path
import pandas as pd
import numpy as np

# Ensure root directory is on sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import PROCESSED_DIR, MODELS_DIR, FEATURES_DIR
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("CatalystTrainer")

def run_training():
    logger.info("================================================================")
    logger.info("   ZOHO CATALYST & PRODUCTION F1 STRATEGY ML TRAINING PIPELINE   ")
    logger.info("================================================================")

    # 1. Locate and load the dataset
    parquet_path = PROCESSED_DIR / "f1_catalyst_training_data.parquet"
    csv_path = PROCESSED_DIR / "f1_catalyst_training_data.csv"
    all_cleaned_path = PROCESSED_DIR / "all_races_cleaned.parquet"

    if parquet_path.exists():
        logger.info(f"Loading high-volume training data from: {parquet_path}")
        df = pd.read_parquet(parquet_path)
    elif all_cleaned_path.exists():
        logger.info(f"Loading high-volume training data from: {all_cleaned_path}")
        df = pd.read_parquet(all_cleaned_path)
    elif csv_path.exists():
        logger.info(f"Loading high-volume training data from: {csv_path}")
        df = pd.read_csv(csv_path)
    else:
        logger.error(f"No training data found in {PROCESSED_DIR}!")
        logger.info("Run `python scripts/bulk_download_data.py` first to generate data.")
        return False

    total_records = len(df)
    clean_laps = int(df["is_clean_green_lap"].sum()) if "is_clean_green_lap" in df.columns else total_records
    pit_stops = int(df["is_pit_in_lap"].sum()) if "is_pit_in_lap" in df.columns else 0

    logger.info(f"Dataset Overview:")
    logger.info(f"  • Total Historical Records: {total_records:,}")
    logger.info(f"  • Clean Green Racing Laps: {clean_laps:,}")
    logger.info(f"  • Historical Pit Stops:     {pit_stops:,}")
    if "season" in df.columns:
        logger.info(f"  • Seasons Covered:          {sorted(df['season'].unique().tolist())}")
    if "driver" in df.columns:
        logger.info(f"  • Unique Drivers:           {df['driver'].nunique()} drivers")
    if "compound" in df.columns:
        logger.info(f"  • Compounds Represented:    {df['compound'].unique().tolist()}")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    FEATURES_DIR.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------
    # 2. Train Model A: Lap Time Regressor
    # -------------------------------------------------------------
    logger.info("\n--- [Step 1/3] Training Model A: Lap-Time Predictor ---")
    lap_model = LapTimeModel()
    # Test on most recent season (e.g. 2024), train on earlier seasons
    test_season = 2024 if 2024 in df["season"].values else df["season"].max()
    metrics_a = lap_model.train(df, test_season=int(test_season))
    logger.info(f"Model A Training Complete:")
    logger.info(f"  • Algorithm:       {metrics_a.get('model_type', 'LightGBM / Regressor')}")
    logger.info(f"  • Train Samples:   {metrics_a.get('train_samples', 0):,}")
    logger.info(f"  • Test Samples:    {metrics_a.get('test_samples', 0):,}")
    logger.info(f"  • Test MAE:        {metrics_a.get('mae', 0.0):.4f} seconds")
    logger.info(f"  • Test RMSE:       {metrics_a.get('rmse', 0.0):.4f} seconds")
    logger.info(f"  • Test R² Score:   {metrics_a.get('r2', 0.0):.4f}")

    # -------------------------------------------------------------
    # 3. Train Model B: Tyre Degradation Curves
    # -------------------------------------------------------------
    logger.info("\n--- [Step 2/3] Training Model B: Tyre Degradation Estimator ---")
    deg_model = TyreDegradationModel()
    metrics_b = deg_model.fit_from_laps(df)
    fitted_rates = metrics_b.get("fitted_rates_s_per_lap", {})
    logger.info(f"Model B Training Complete:")
    logger.info(f"  • Fitted Compound Degradation: {fitted_rates}")
    logger.info(f"  • Total Laps Analyzed:        {total_records:,}")

    # -------------------------------------------------------------
    # 4. Calibrate Model C: Pit Stop Loss
    # -------------------------------------------------------------
    logger.info("\n--- [Step 3/3] Calibrating Model C: Pit-Stop Loss Model ---")
    pit_model = PitLossModel()
    pit_records = df[df["is_pit_in_lap"] == True].to_dict(orient="records") if "is_pit_in_lap" in df.columns else []
    metrics_c = pit_model.calibrate_from_measurements(pit_records)
    logger.info(f"Model C Calibration Complete:")
    logger.info(f"  • Total Pit Stops Analyzed:   {metrics_c.get('samples_analyzed', len(pit_records)):,}")
    logger.info(f"  • Benchmark Stationary Swap:  {metrics_c.get('mean_stationary_s', 2.8):.2f}s")
    logger.info(f"  • Pit Delta Time:             {metrics_c.get('pit_lane_delta_s', 21.5):.2f}s")

    # -------------------------------------------------------------
    # 5. Export Integrated Training Summary
    # -------------------------------------------------------------
    summary_path = MODELS_DIR / "training_summary.json"
    summary_data = {
        "status": "ready",
        "dataset_total_laps": total_records,
        "clean_green_laps": clean_laps,
        "pit_stops_analyzed": pit_stops,
        "seasons": sorted([int(s) for s in df["season"].unique()]) if "season" in df.columns else [],
        "models": {
            "lap_time_model": metrics_a,
            "degradation_model": metrics_b,
            "pit_loss_model": metrics_c
        },
        "target_zoho_catalyst": {
            "quickml_csv_path": str(csv_path),
            "appsail_parquet_path": str(parquet_path),
            "target_variable": "lap_time_s",
            "model_ready": True
        }
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)

    logger.info(f"\nTraining summary saved to: {summary_path}")
    logger.info("All model artifacts updated in `data/models/` successfully!")
    return True

if __name__ == "__main__":
    run_training()
