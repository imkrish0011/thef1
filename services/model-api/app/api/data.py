"""Data Explorer & Historical Retrieval Endpoints."""
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query
import pandas as pd

from ml.src.f1_strategy.config import (
    CIRCUIT_DATABASE,
    SUPPORTED_SEASONS,
    PROCESSED_DIR,
    RAW_DIR
)

router = APIRouter(tags=["Data Explorer"])

DRIVERS_DATABASE: List[Dict[str, str]] = [
    {"code": "VER", "number": "1", "name": "Max Verstappen", "team": "Red Bull Racing"},
    {"code": "PER", "number": "11", "name": "Sergio Perez", "team": "Red Bull Racing"},
    {"code": "NOR", "number": "4", "name": "Lando Norris", "team": "McLaren"},
    {"code": "PIA", "number": "81", "name": "Oscar Piastri", "team": "McLaren"},
    {"code": "LEC", "number": "16", "name": "Charles Leclerc", "team": "Ferrari"},
    {"code": "SAI", "number": "55", "name": "Carlos Sainz", "team": "Ferrari"},
    {"code": "HAM", "number": "44", "name": "Lewis Hamilton", "team": "Mercedes"},
    {"code": "RUS", "number": "63", "name": "George Russell", "team": "Mercedes"},
    {"code": "ALO", "number": "14", "name": "Fernando Alonso", "team": "Aston Martin"},
    {"code": "STR", "number": "18", "name": "Lance Stroll", "team": "Aston Martin"},
    {"code": "TSU", "number": "22", "name": "Yuki Tsunoda", "team": "RB"},
    {"code": "RIC", "number": "3", "name": "Daniel Ricciardo", "team": "RB"},
    {"code": "HUL", "number": "27", "name": "Nico Hulkenberg", "team": "Haas"},
    {"code": "MAG", "number": "20", "name": "Kevin Magnussen", "team": "Haas"},
    {"code": "ALB", "number": "23", "name": "Alexander Albon", "team": "Williams"},
    {"code": "COL", "number": "43", "name": "Franco Colapinto", "team": "Williams"},
    {"code": "GAS", "number": "10", "name": "Pierre Gasly", "team": "Alpine"},
    {"code": "OCO", "number": "31", "name": "Esteban Ocon", "team": "Alpine"},
    {"code": "BOT", "number": "77", "name": "Valtteri Bottas", "team": "Kick Sauber"},
    {"code": "ZHO", "number": "24", "name": "Guanyu Zhou", "team": "Kick Sauber"}
]

@router.get("/circuits")
def get_circuits():
    """List all supported F1 circuits with baseline characteristics."""
    result = []
    for cid, data in CIRCUIT_DATABASE.items():
        result.append({
            "id": cid,
            **data
        })
    return result

@router.get("/drivers")
def get_drivers():
    """List official F1 drivers."""
    return DRIVERS_DATABASE

@router.get("/seasons")
def get_seasons():
    """List supported seasons."""
    return {"seasons": SUPPORTED_SEASONS, "current_season": 2024}

@router.get("/events")
def get_events(season: Optional[int] = Query(None)):
    """List all downloaded and available race events."""
    events = []
    fastf1_raw = RAW_DIR / "fastf1"
    
    if fastf1_raw.exists():
        for d in sorted(fastf1_raw.iterdir()):
            if d.is_dir() and "_R" in d.name:
                parts = d.name.split("_R")
                ev_season = int(parts[0])
                ev_round = int(parts[1])
                
                if season is not None and ev_season != season:
                    continue

                laps_file = d / "laps.parquet"
                laps_count = 0
                if laps_file.exists():
                    try:
                        df = pd.read_parquet(laps_file, columns=["lap_number"])
                        laps_count = len(df)
                    except Exception:
                        pass

                events.append({
                    "season": ev_season,
                    "round": ev_round,
                    "event_key": d.name,
                    "laps_recorded": laps_count,
                    "is_ready": laps_count > 0
                })
    return events

@router.get("/events/{season}/{round_num}/laps")
def get_event_laps(season: int, round_num: int, driver: Optional[str] = None):
    """Retrieve cleaned lap timing telemetry for a specific Grand Prix."""
    processed_file = PROCESSED_DIR / f"{season}_R{round_num:02d}_cleaned.parquet"
    raw_file = RAW_DIR / "fastf1" / f"{season}_R{round_num:02d}" / "laps.parquet"

    target_file = processed_file if processed_file.exists() else raw_file
    if not target_file.exists():
        raise HTTPException(status_code=404, detail=f"No timing data found for {season} Round {round_num}")

    df = pd.read_parquet(target_file)
    if driver:
        df = df[df["driver"].str.upper() == driver.upper()]

    # Limit to essentials for network efficiency
    cols = [c for c in ["lap_number", "driver", "lap_time_s", "stint", "compound", "tyre_life", "track_status", "is_pit_in_lap", "is_pit_out_lap"] if c in df.columns]
    records = df[cols].head(500).to_dict(orient="records")
    return records

@router.get("/events/{season}/{round_num}/results")
def get_event_results(season: int, round_num: int):
    """Retrieve race classification results."""
    results_file = RAW_DIR / "fastf1" / f"{season}_R{round_num:02d}" / "results.json"
    if not results_file.exists():
        raise HTTPException(status_code=404, detail=f"No results found for {season} Round {round_num}")
    
    with open(results_file, "r", encoding="utf-8") as f:
        return json.load(f)

@router.get("/data/quality")
@router.get("/quality")
def get_data_quality():
    """Retrieve dataset quality from the signed-off manifest, without fabricated fallbacks."""
    manifest_file = Path(__file__).resolve().parents[2] / "data" / "manifests" / "dataset_manifest.json"
    unavailable = {
        "status": "UNAVAILABLE",
        "manifest_verified": False,
        "provenance": "UNAVAILABLE",
        "detail": "Authoritative dataset manifest is missing or could not be read."
    }

    if not manifest_file.exists():
        return unavailable

    try:
        with open(manifest_file, "r", encoding="utf-8") as mf:
            manifest = json.load(mf)
    except (OSError, json.JSONDecodeError):
        return unavailable

    sample_counts = manifest.get("sample_counts")
    partitions = manifest.get("chronological_partitions")
    manifest_verified = (
        isinstance(sample_counts, dict)
        and isinstance(partitions, dict)
        and all(isinstance(sample_counts.get(key), (int, float)) and sample_counts[key] > 0 for key in (
            "total_clean_green_laps", "total_authentic_pit_stops", "total_tyre_stints"
        ))
        and all(isinstance(partition, dict) and isinstance(partition.get("laps"), (int, float)) and partition["laps"] > 0
                for partition in partitions.values())
    )

    return {
        "status": "VERIFIED" if manifest_verified else "INVALID",
        "manifest_verified": manifest_verified,
        "manifest_version": manifest.get("manifest_version"),
        "sample_counts": sample_counts if isinstance(sample_counts, dict) else {},
        "chronological_partitions": partitions if isinstance(partitions, dict) else {},
        "cleaning_rules_applied": [
            rule.get("name") for rule in manifest.get("cleaning_and_filtering_rules", [])
            if isinstance(rule, dict) and rule.get("name")
        ],
        "provenance": "AUTHENTIC_HISTORICAL_DATA" if manifest_verified else "UNAVAILABLE",
        "detail": "Authoritative dataset manifest verified." if manifest_verified else "Dataset manifest is incomplete or invalid."
    }
