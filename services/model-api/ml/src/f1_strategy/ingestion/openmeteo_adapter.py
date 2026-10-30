"""Open-Meteo Historical Weather Adapter.
Enriches race data with verified ambient temperature, humidity, precipitation and wind speed.
"""
import os
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, Optional
import requests
from ml.src.f1_strategy.config import RAW_DIR, OPENMETEO_ARCHIVE_URL
from ml.src.f1_strategy.ingestion.manifest import DownloadManifest

logger = logging.getLogger(__name__)

class OpenMeteoAdapter:
    def __init__(self, base_url: str = OPENMETEO_ARCHIVE_URL):
        self.base_url = base_url
        self.raw_dir = RAW_DIR / "openmeteo"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest = DownloadManifest()
        self.session = requests.Session()

    def get_weather(
        self,
        latitude: float,
        longitude: float,
        date_str: str # Format YYYY-MM-DD
    ) -> Optional[Dict[str, Any]]:
        """Fetch historical weather for a race date and geographic coordinates."""
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": date_str,
            "end_date": date_str,
            "hourly": "temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,surface_pressure",
            "timezone": "UTC"
        }
        for attempt in range(1, 4):
            try:
                resp = self.session.get(self.base_url, params=params, timeout=10)
                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 429:
                    time.sleep(2 * attempt)
                else:
                    logger.warning(f"Open-Meteo returned status {resp.status_code}")
                    time.sleep(1)
            except Exception as e:
                logger.warning(f"Open-Meteo request failed (attempt {attempt}): {e}")
                time.sleep(1.5 * attempt)
        return None

    def download_race_weather(
        self,
        season: int,
        round_number: int,
        latitude: float,
        longitude: float,
        date_str: str
    ) -> Dict[str, Any]:
        target_dir = self.raw_dir / f"{season}_R{round_number:02d}"
        target_dir.mkdir(parents=True, exist_ok=True)

        data = self.get_weather(latitude, longitude, date_str)
        if data:
            with open(target_dir / "weather_hourly.json", "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            self.manifest.record_event(
                source="openmeteo",
                season=season,
                round_number=round_number,
                event_name=f"Round {round_number}",
                status="success",
                details={"date": date_str, "lat": latitude, "lon": longitude}
            )
            return {"status": "success", "file": str(target_dir / "weather_hourly.json")}

        self.manifest.record_event(
            source="openmeteo",
            season=season,
            round_number=round_number,
            event_name=f"Round {round_number}",
            status="failed"
        )
        return {"status": "failed"}
