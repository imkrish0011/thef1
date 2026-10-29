"""CLI / Standalone Script: F1 Machine Learning Training Workflow.
Trains Lap-Time Predictor, Tyre Degradation Model, and Calibrates Pit-Loss Model.
"""
import sys
import logging
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import PROCESSED_DIR, MODELS_DIR
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def main():
    logger.info("=== Starting F1 Machine Learning Training Pipeline ===")
    
    cleaned_file = PROCESSED_DIR / "all_races_cleaned.parquet"
    if not cleaned_file.exists():
        # Check if individual event cleaned parquets exist
        individual_files = list(PROCESSED_DIR.glob("*_cleaned.parquet"))
        if individual_files:
            logger.info(f"Synthesizing {len(individual_files)} individual cleaned event files...")
            dfs = [pd.read_parquet(f) for f in individual_files]
            df = pd.concat(dfs, ignore_index=True)
            df.to_parquet(cleaned_file, index=False)
        else:
            logger.error("No cleaned data found! Run ingestion and preprocessing first.")
            return

    df = pd.read_parquet(cleaned_file)
    logger.info(f"Loaded {len(df)} records from {cleaned_file}")

    # 1. Train Model A: Lap Time Predictor
    logger.info("1/3: Training Model A (Lap-Time Prediction)...")
    lap_model = LapTimeModel()
    metrics_a = lap_model.train(df, test_season=2024)
    logger.info(f"Model A Metrics: MAE={metrics_a['mae']}s, RMSE={metrics_a['rmse']}s, R²={metrics_a['r2']}")

    # 2. Train Model B: Tyre Degradation Estimator
    logger.info("2/3: Training Model B (Tyre Degradation Curves)...")
    deg_model = TyreDegradationModel()
    metrics_b = deg_model.fit_from_laps(df)
    logger.info(f"Model B Result: {metrics_b}")

    # 3. Calibrate Model C: Pit Stop Loss
    logger.info("3/3: Calibrating Model C (Pit-Stop Loss)...")
    pit_model = PitLossModel()
    pit_records = df[df["is_pit_in_lap"] == True].to_dict(orient="records")
    metrics_c = pit_model.calibrate_from_measurements(pit_records)
    logger.info(f"Model C Result: {metrics_c}")

    logger.info("=== Model Training Completed Successfully ===")

if __name__ == "__main__":
    main()
