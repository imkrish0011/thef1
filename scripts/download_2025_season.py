"""Download authentic 2025 Formula 1 Grand Prix sessions via Unified Ingester."""
import sys
import time
import logging
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.ingestion.unified_ingester import UnifiedIngester

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("Download2025")

def download_2025(rounds_to_download=10):
    ingester = UnifiedIngester()
    season = 2025
    logger.info(f"Starting authentic download for {season} season (Rounds 1 to {rounds_to_download})...")
    
    total_laps = 0
    success_count = 0
    
    for rnd in range(1, rounds_to_download + 1):
        try:
            logger.info(f"Downloading 2025 Round {rnd}...")
            res = ingester.ingest_event(season, rnd, force=False)
            status = res.get("status")
            laps = res.get("laps_count", 0)
            logger.info(f"  Round {rnd}: status={status}, laps={laps}")
            if status in ("success", "cached"):
                success_count += 1
                total_laps += laps
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"Error downloading 2025 Round {rnd}: {e}")
            
    logger.info(f"Finished 2025 downloads: {success_count} events, {total_laps} total laps recorded.")
    return success_count, total_laps

if __name__ == "__main__":
    download_2025(10)
