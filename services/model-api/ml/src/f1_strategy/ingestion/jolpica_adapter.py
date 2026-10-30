"""Jolpica-F1 (Ergast successor) Data Ingestion Adapter.
Provides historical results, official pit stop durations, and qualifying benchmarks.
"""
import os
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import requests
from ml.src.f1_strategy.config import RAW_DIR, JOLPICA_BASE_URL
from ml.src.f1_strategy.ingestion.manifest import DownloadManifest

logger = logging.getLogger(__name__)

class JolpicaAdapter:
    def __init__(self, base_url: str = JOLPICA_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.raw_dir = RAW_DIR / "jolpica"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest = DownloadManifest()
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "F1PitStrategyAI/1.0"})

    def _get(self, path: str, max_retries: int = 3) -> Optional[Dict[str, Any]]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        for attempt in range(1, max_retries + 1):
            try:
                resp = self.session.get(url, timeout=12)
                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 404:
                    return None
                time.sleep(1)
            except Exception as e:
                logger.warning(f"Jolpica request error {url} (attempt {attempt}/{max_retries}): {e}")
                time.sleep(1.5 * attempt)
        return None

    def get_season_races(self, season: int) -> List[Dict[str, Any]]:
        """Fetch list of races for a season."""
        data = self._get(f"{season}/races.json?limit=100")
        if data and "MRData" in data and "RaceTable" in data["MRData"]:
            return data["MRData"]["RaceTable"].get("Races", [])
        return []

    def get_pit_stops(self, season: int, round_number: int) -> List[Dict[str, Any]]:
        """Fetch pit stop table (lap, stop, time, duration) for an event."""
        data = self._get(f"{season}/{round_number}/pitstops.json?limit=100")
        if data and "MRData" in data and "RaceTable" in data["MRData"]:
            races = data["MRData"]["RaceTable"].get("Races", [])
            if races and "PitStops" in races[0]:
                return races[0]["PitStops"]
        return []

    def download_event_metadata(self, season: int, round_number: int) -> Dict[str, Any]:
        """Download and cache Jolpica race results and pit stops."""
        target_dir = self.raw_dir / f"{season}_R{round_number:02d}"
        target_dir.mkdir(parents=True, exist_ok=True)

        pit_stops = self.get_pit_stops(season, round_number)
        with open(target_dir / "pitstops.json", "w", encoding="utf-8") as f:
            json.dump(pit_stops, f, indent=2)

        self.manifest.record_event(
            source="jolpica",
            season=season,
            round_number=round_number,
            event_name=f"Round {round_number}",
            status="success" if pit_stops else "empty",
            records_count=len(pit_stops)
        )

        return {
            "status": "success" if pit_stops else "empty",
            "pit_stops_count": len(pit_stops)
        }
