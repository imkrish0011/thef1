"""FastF1 Data Ingestion Adapter.
Retrieves official FIA timing, telemetry, results, and track weather.
"""
import os
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
from ml.src.f1_strategy.config import RAW_DIR, CACHE_DIR, FASTF1_CACHE_ENABLED
from ml.src.f1_strategy.ingestion.manifest import DownloadManifest

logger = logging.getLogger(__name__)

class FastF1Adapter:
    def __init__(self, cache_dir: Optional[Path] = None, enable_cache: bool = FASTF1_CACHE_ENABLED):
        self.cache_dir = cache_dir or (CACHE_DIR / "fastf1")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir = RAW_DIR / "fastf1"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest = DownloadManifest()
        
        # Configure FastF1 internal cache if enabled
        if enable_cache:
            try:
                import fastf1
                fastf1.Cache.enable_cache(str(self.cache_dir))
                logger.info(f"FastF1 cache enabled at {self.cache_dir}")
            except Exception as e:
                logger.warning(f"Could not initialize FastF1 disk cache: {e}")

    def get_schedule(self, season: int) -> pd.DataFrame:
        """Fetch the official Grand Prix calendar for a season."""
        import fastf1
        try:
            schedule = fastf1.get_event_schedule(season)
            # Filter only official race events
            race_events = schedule[schedule["EventFormat"] != "testing"].copy()
            return race_events
        except Exception as e:
            logger.error(f"Failed to fetch schedule for season {season}: {e}")
            raise

    def download_event(
        self,
        season: int,
        round_number: int,
        event_name: Optional[str] = None,
        force: bool = False,
        include_telemetry: bool = False
    ) -> Dict[str, Any]:
        """Download and extract session laps, results, and weather for a race event."""
        import fastf1

        event_dir = self.raw_dir / f"{season}_R{round_number:02d}"
        event_dir.mkdir(parents=True, exist_ok=True)
        
        manifest_key = f"fastf1_{season}_R{round_number:02d}"
        if not force and self.manifest.is_event_downloaded("fastf1", season, round_number):
            laps_file = event_dir / "laps.parquet"
            if laps_file.exists():
                logger.info(f"Event {season} R{round_number} already downloaded. Skipping.")
                return {
                    "season": season,
                    "round": round_number,
                    "status": "cached",
                    "path": str(event_dir)
                }

        logger.info(f"Fetching FastF1 race data for {season} Round {round_number}...")
        
        max_retries = 1
        last_error = None
        
        for attempt in range(1, max_retries + 1):
            try:
                session = fastf1.get_session(season, round_number, "R")
                # Load laps safely without breaking on optional telemetry or race control message streams
                session.load(laps=True, telemetry=include_telemetry, weather=False, messages=False)
                
                resolved_event_name = event_name or getattr(session.event, "EventName", f"Round {round_number}")
                
                # Try loading weather safely if available
                try:
                    session.load(laps=False, telemetry=False, weather=True, messages=False)
                except Exception:
                    pass
                
                # 1. Process Laps
                laps_df = session.laps.copy()
                laps_records: List[Dict[str, Any]] = []
                
                for _, row in laps_df.iterrows():
                    lap_time_sec = row["LapTime"].total_seconds() if pd.notnull(row["LapTime"]) else None
                    pit_in_sec = row["PitInTime"].total_seconds() if pd.notnull(row["PitInTime"]) else None
                    pit_out_sec = row["PitOutTime"].total_seconds() if pd.notnull(row["PitOutTime"]) else None
                    s1_sec = row["Sector1Time"].total_seconds() if pd.notnull(row["Sector1Time"]) else None
                    s2_sec = row["Sector2Time"].total_seconds() if pd.notnull(row["Sector2Time"]) else None
                    s3_sec = row["Sector3Time"].total_seconds() if pd.notnull(row["Sector3Time"]) else None
                    
                    laps_records.append({
                        "season": season,
                        "round": round_number,
                        "event_name": resolved_event_name,
                        "driver": str(row["Driver"]),
                        "driver_number": str(row["DriverNumber"]),
                        "team": str(row["Team"]),
                        "lap_number": int(row["LapNumber"]) if pd.notnull(row["LapNumber"]) else None,
                        "lap_time_s": lap_time_sec,
                        "stint": int(row["Stint"]) if pd.notnull(row["Stint"]) else 1,
                        "compound": str(row["Compound"]).upper() if pd.notnull(row["Compound"]) else "UNKNOWN",
                        "tyre_life": int(row["TyreLife"]) if pd.notnull(row["TyreLife"]) else None,
                        "fresh_tyre": bool(row["FreshTyre"]) if pd.notnull(row["FreshTyre"]) else None,
                        "track_status": str(row["TrackStatus"]) if pd.notnull(row["TrackStatus"]) else "1",
                        "is_accurate": bool(row["IsAccurate"]) if pd.notnull(row["IsAccurate"]) else False,
                        "pit_in_s": pit_in_sec,
                        "pit_out_s": pit_out_sec,
                        "sector1_s": s1_sec,
                        "sector2_s": s2_sec,
                        "sector3_s": s3_sec
                    })
                
                clean_laps_df = pd.DataFrame(laps_records)
                laps_parquet = event_dir / "laps.parquet"
                clean_laps_df.to_parquet(laps_parquet, index=False)
                
                # 2. Process Results
                results_df = session.results.copy()
                results_records: List[Dict[str, Any]] = []
                for _, row in results_df.iterrows():
                    results_records.append({
                        "season": season,
                        "round": round_number,
                        "event_name": resolved_event_name,
                        "driver_number": str(row.get("DriverNumber", "")),
                        "broadcast_name": str(row.get("BroadcastName", "")),
                        "abbreviation": str(row.get("Abbreviation", "")),
                        "team_name": str(row.get("TeamName", "")),
                        "grid_position": int(row["GridPosition"]) if pd.notnull(row.get("GridPosition")) else None,
                        "position": int(row["Position"]) if pd.notnull(row.get("Position")) else None,
                        "classified_position": str(row.get("ClassifiedPosition", "")),
                        "status": str(row.get("Status", "")),
                        "points": float(row["Points"]) if pd.notnull(row.get("Points")) else 0.0
                    })
                results_json = event_dir / "results.json"
                with open(results_json, "w", encoding="utf-8") as f:
                    json.dump(results_records, f, indent=2)

                # 3. Process Weather
                weather_df = session.weather_data.copy() if hasattr(session, "weather_data") and session.weather_data is not None else pd.DataFrame()
                weather_records: List[Dict[str, Any]] = []
                if not weather_df.empty:
                    for _, row in weather_df.iterrows():
                        time_sec = row["Time"].total_seconds() if pd.notnull(row.get("Time")) else None
                        weather_records.append({
                            "time_s": time_sec,
                            "air_temp": float(row["AirTemp"]) if pd.notnull(row.get("AirTemp")) else None,
                            "track_temp": float(row["TrackTemp"]) if pd.notnull(row.get("TrackTemp")) else None,
                            "humidity": float(row["Humidity"]) if pd.notnull(row.get("Humidity")) else None,
                            "pressure": float(row["Pressure"]) if pd.notnull(row.get("Pressure")) else None,
                            "rainfall": bool(row["Rainfall"]) if pd.notnull(row.get("Rainfall")) else False,
                            "wind_speed": float(row["WindSpeed"]) if pd.notnull(row.get("WindSpeed")) else None,
                            "wind_direction": float(row["WindDirection"]) if pd.notnull(row.get("WindDirection")) else None
                        })
                weather_json = event_dir / "weather.json"
                with open(weather_json, "w", encoding="utf-8") as f:
                    json.dump(weather_records, f, indent=2)

                # 4. Manifest update
                self.manifest.record_event(
                    source="fastf1",
                    season=season,
                    round_number=round_number,
                    event_name=resolved_event_name,
                    status="success",
                    records_count=len(clean_laps_df),
                    details={
                        "drivers_count": len(results_records),
                        "has_weather": len(weather_records) > 0,
                        "dir": str(event_dir)
                    }
                )
                
                logger.info(f"Successfully downloaded {season} R{round_number} ({resolved_event_name}): {len(clean_laps_df)} laps.")
                return {
                    "season": season,
                    "round": round_number,
                    "event_name": resolved_event_name,
                    "status": "success",
                    "laps_count": len(clean_laps_df),
                    "dir": str(event_dir)
                }

            except Exception as e:
                last_error = str(e)
                logger.warning(f"Attempt {attempt}/{max_retries} failed for {season} R{round_number}: {e}")
                time.sleep(2 * attempt)

        # If all retries failed
        self.manifest.record_event(
            source="fastf1",
            season=season,
            round_number=round_number,
            event_name=event_name or f"Round {round_number}",
            status="failed",
            error_message=last_error
        )
        return {
            "season": season,
            "round": round_number,
            "status": "failed",
            "error": last_error
        }
