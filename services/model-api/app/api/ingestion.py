"""Data Ingestion Management and Status API Route."""
import logging
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Query
from ml.src.f1_strategy.ingestion.manifest import DownloadManifest
from ml.src.f1_strategy.ingestion.fastf1_adapter import FastF1Adapter

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Data Ingestion"])

manifest = DownloadManifest()

def run_download_job(season: int, round_number: int):
    try:
        adapter = FastF1Adapter()
        adapter.download_event(season, round_number)
    except Exception as e:
        logger.error(f"Background download failed for {season} R{round_number}: {e}")

@router.get("/ingestion/status")
def get_ingestion_status():
    """Retrieve status of data sources and downloaded events."""
    return manifest.get_summary()

@router.post("/ingestion/trigger")
def trigger_ingestion(
    season: int = Query(2024, ge=2018, le=2024),
    round_number: int = Query(1, ge=1, le=24),
    background_tasks: BackgroundTasks = None
):
    """Trigger background ingestion for a specific season and round."""
    if background_tasks:
        background_tasks.add_task(run_download_job, season, round_number)
        return {
            "status": "queued",
            "message": f"Ingestion queued for {season} Round {round_number}."
        }
    else:
        # Synchronous fallback
        run_download_job(season, round_number)
        return {
            "status": "completed",
            "message": f"Ingestion executed for {season} Round {round_number}."
        }
