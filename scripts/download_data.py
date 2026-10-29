"""CLI / Standalone Script: F1 Data Acquisition Pipeline.
Downloads real historical F1 sessions from FastF1, Jolpica, OpenF1, and Open-Meteo.
"""
import sys
import os
import argparse
import logging
from pathlib import Path

# Ensure root directory is on python path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import SUPPORTED_SEASONS, CIRCUIT_DATABASE
from ml.src.f1_strategy.ingestion.unified_ingester import UnifiedIngester
from ml.src.f1_strategy.ingestion.manifest import DownloadManifest

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def run_sample_pipeline(season: int = 2024, round_number: int = 1):
    """Download a single event to verify the full ingestion stack."""
    logger.info(f"=== Testing Ingestion Pipeline on Sample Event: {season} Round {round_number} ===")
    ingester = UnifiedIngester()
    res = ingester.ingest_event(season, round_number, force=True)
    logger.info(f"Sample Ingestion Result: {res}")
    manifest = DownloadManifest()
    summary = manifest.get_summary()
    logger.info(f"Pipeline verification complete. Manifest summary: {summary}")
    return summary

def run_batch_download(seasons: list, max_rounds_per_season: int = 5):
    """Batch download events across configured historical seasons."""
    ingester = UnifiedIngester()
    manifest = DownloadManifest()

    for season in seasons:
        logger.info(f"=== Processing Season {season} ===")
        for rnd in range(1, max_rounds_per_season + 1):
            logger.info(f"Downloading Season {season} Round {rnd}...")
            try:
                ingester.ingest_event(season, rnd)
            except Exception as e:
                logger.error(f"Error downloading {season} R{rnd}: {e}")

    logger.info("Batch download complete.")
    logger.info(f"Final Manifest Summary: {manifest.get_summary()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="F1 Historical Data Download")
    parser.add_argument("--sample", action="store_true", help="Run sample pipeline on a single race")
    parser.add_argument("--season", type=int, default=2024, help="Season for sample run")
    parser.add_argument("--round", type=int, default=1, help="Round number for sample run")
    parser.add_argument("--batch", action="store_true", help="Run batch download across recent seasons")
    parser.add_argument("--max-rounds", type=int, default=4, help="Max rounds per season for batch")
    
    args = parser.parse_args()

    if args.sample or not args.batch:
        run_sample_pipeline(season=args.season, round_number=args.round)
    else:
        # Batch over supported seasons
        target_seasons = [2023, 2024] # High density recent seasons
        run_batch_download(target_seasons, max_rounds_per_season=args.max_rounds)
