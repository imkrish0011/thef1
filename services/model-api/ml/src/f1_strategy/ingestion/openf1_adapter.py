"""OpenF1 Data Ingestion Adapter.
Retrieves high-resolution pit stop timings, intervals, and stint data.
"""
import os
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import requests
from ml.src.f1_strategy.config import RAW_DIR, OPENF1_BASE_URL
from ml.src.f1_strategy.ingestion.manifest import DownloadManifest

logger = logging.getLogger(__name__)

class OpenF1Adapter:
    def __init__(self, base_url: str = OPENF1_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.raw_dir = RAW_DIR / "openf1"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest = DownloadManifest()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "F1PitStrategyAI/1.0"
        })

    def _get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, max_retries: int = 3) -> Any:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        for attempt in range(1, max_retries + 1):
            try:
                resp = self.session.get(url, params=params, timeout=12)
                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 429: # Rate limit
                    wait_sec = 2 ** attempt
                    logger.warning(f"OpenF1 rate limit encountered (429). Retrying in {wait_sec}s...")
                    time.sleep(wait_sec)
                elif resp.status_code == 404:
                    logger.info(f"OpenF1 endpoint returned 404: {url}")
                    return []
                else:
                    logger.warning(f"OpenF1 HTTP {resp.status_code} for {url}")
                    time.sleep(1)
            except Exception as e:
                logger.warning(f"OpenF1 request error (attempt {attempt}/{max_retries}): {e}")
                time.sleep(1.5 * attempt)
        return []

    def get_sessions(self, year: int) -> List[Dict[str, Any]]:
        """Fetch sessions for a given year."""
        params = {"year": year, "session_name": "Race"}
        data = self._get("sessions", params=params)
        return data if isinstance(data, list) else []

    def get_pit_stops(self, session_key: int) -> List[Dict[str, Any]]:
        """Fetch pit stop records (pit lane duration, lap number) for a session."""
        params = {"session_key": session_key}
        data = self._get("pit", params=params)
        return data if isinstance(data, list) else []

    def get_stints(self, session_key: int) -> List[Dict[str, Any]]:
        """Fetch tyre stints for a session."""
        params = {"session_key": session_key}
        data = self._get("stints", params=params)
        return data if isinstance(data, list) else []

    def get_laps(self, session_key: int) -> List[Dict[str, Any]]:
        """Fetch high-precision official lap times for all drivers in a session."""
        params = {"session_key": session_key}
        data = self._get("laps", params=params)
        return data if isinstance(data, list) else []

    def download_race_details(self, season: int, round_number: int, session_key: Optional[int] = None) -> Dict[str, Any]:
        """Download pit and stint telemetry from OpenF1 and save to disk."""
        target_dir = self.raw_dir / f"{season}_R{round_number:02d}"
        target_dir.mkdir(parents=True, exist_ok=True)

        if not session_key:
            sessions = self.get_sessions(season)
            matching = [s for s in sessions if s.get("round_number") == round_number]
            if matching:
                session_key = matching[0].get("session_key")
            elif sessions and round_number <= len(sessions):
                session_key = sessions[round_number - 1].get("session_key")

        if not session_key:
            logger.info(f"OpenF1 session key not found for {season} R{round_number}")
            return {"status": "skipped", "reason": "session_key_not_found"}

        pit_data = self.get_pit_stops(session_key)
        stint_data = self.get_stints(session_key)

        with open(target_dir / "pit_stops.json", "w", encoding="utf-8") as f:
            json.dump(pit_data, f, indent=2)

        with open(target_dir / "stints.json", "w", encoding="utf-8") as f:
            json.dump(stint_data, f, indent=2)

        self.manifest.record_event(
            source="openf1",
            season=season,
            round_number=round_number,
            event_name=f"Round {round_number}",
            status="success",
            records_count=len(pit_data),
            details={"session_key": session_key, "stints_count": len(stint_data)}
        )

        return {
            "status": "success",
            "pit_stops_count": len(pit_data),
            "stints_count": len(stint_data),
            "session_key": session_key
        }
