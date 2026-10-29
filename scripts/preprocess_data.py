"""CLI / Standalone Script: Data Preprocessing & Quality Reporting.
Cleans raw telemetry and outputs standardized Parquet datasets.
"""
import sys
import logging
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.preprocessing.cleaner import RaceDataCleaner

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting Data Preprocessing Pipeline...")
    cleaner = RaceDataCleaner()
    df = cleaner.clean_all_downloaded()
    if df.empty:
        logger.warning("No raw data was cleaned or no raw events found.")
    else:
        logger.info(f"Successfully processed {len(df)} total laps.")
        logger.info(f"Clean green laps available for ML: {int(df['is_clean_green_lap'].sum())}")
        logger.info(f"Pit stops identified: {int(df['is_pit_in_lap'].sum())}")

if __name__ == "__main__":
    main()
