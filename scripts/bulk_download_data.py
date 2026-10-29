"""Bulk Historical F1 Data Acquisition & Catalyst Dataset Generator.
Downloads high-density race datasets across multiple full championship seasons.
"""
import sys
import os
import argparse
import logging
from pathlib import Path
import pandas as pd
import time
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import RAW_DIR, PROCESSED_DIR, JOLPICA_BASE_URL
from ml.src.f1_strategy.ingestion.unified_ingester import UnifiedIngester
from ml.src.f1_strategy.preprocessing.cleaner import RaceDataCleaner
from ml.src.f1_strategy.ingestion.manifest import DownloadManifest

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def get_season_rounds(season: int) -> int:
    try:
        url = f"{JOLPICA_BASE_URL}/{season}/races.json?limit=100"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            races = resp.json().get("MRData", {}).get("RaceTable", {}).get("Races", [])
            return len(races)
    except Exception as e:
        logger.warning(f"Could not fetch rounds count for {season}: {e}")
    return 22

def main():
    parser = argparse.ArgumentParser(description="Bulk Download F1 Data for Catalyst Training")
    parser.add_argument("--seasons", type=str, default="2022,2023,2024", help="Comma-separated seasons")
    parser.add_argument("--max-rounds-per-season", type=int, default=15, help="Rounds per season to ingest")
    parser.add_argument("--force", action="store_true", help="Force re-download")
    args = parser.parse_args()

    seasons = [int(s.strip()) for s in args.seasons.split(",") if s.strip()]
    logger.info(f"=== Starting High-Volume Data Acquisition for Seasons: {seasons} ===")

    ingester = UnifiedIngester()
    manifest = DownloadManifest()

    total_downloaded_events = 0
    total_laps_accumulated = 0

    for season in seasons:
        available_rounds = get_season_rounds(season)
        rounds_to_fetch = min(available_rounds, args.max_rounds_per_season)
        logger.info(f"\n--- Season {season}: Ingesting {rounds_to_fetch} Grand Prix Events ---")

        for rnd in range(1, rounds_to_fetch + 1):
            try:
                res = ingester.ingest_event(season, rnd, force=args.force)
                if res.get("status") in ("success", "cached"):
                    total_downloaded_events += 1
                    total_laps_accumulated += res.get("laps_count", 1000)
                time.sleep(0.15)
            except Exception as e:
                logger.error(f"Error on {season} R{rnd}: {e}")

    logger.info(f"\n=== Ingestion Complete: {total_downloaded_events} events processed ===")
    logger.info("Running Data Cleaning & Catalyst Parquet / CSV Synthesis...")

    cleaner = RaceDataCleaner()
    df_cleaned = cleaner.clean_all_downloaded()

    if not df_cleaned.empty:
        # Export specialized formats for Zoho Catalyst QuickML and AppSail
        csv_path = PROCESSED_DIR / "f1_catalyst_training_data.csv"
        parquet_path = PROCESSED_DIR / "f1_catalyst_training_data.parquet"

        # Select relevant columns for training
        train_cols = [
            "season", "round", "event_name", "driver", "driver_number", "team", "compound", "lap_number",
            "lap_time_s", "stint", "tyre_life", "track_status",
            "is_clean_green_lap", "clean_pace_rolling", "is_pit_in_lap"
        ]
        available_cols = [c for c in train_cols if c in df_cleaned.columns]
        training_subset = df_cleaned[available_cols].copy()

        training_subset.to_csv(csv_path, index=False)
        training_subset.to_parquet(parquet_path, index=False)

        logger.info(f"Generated Catalyst Training Datasets:")
        logger.info(f"• CSV: {csv_path} ({len(training_subset)} rows, {csv_path.stat().st_size / 1024:.1f} KB)")
        logger.info(f"• Parquet: {parquet_path} ({parquet_path.stat().st_size / 1024:.1f} KB)")
        logger.info(f"• Clean Green Laps for ML: {int(training_subset['is_clean_green_lap'].sum())}")
        logger.info(f"• Pit Stops for Calibration: {int(training_subset['is_pit_in_lap'].sum())}")
    else:
        logger.warning("No cleaned data produced.")

if __name__ == "__main__":
    main()
