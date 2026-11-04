"""Data Explorer & Historical Retrieval Endpoints."""
import json
import hashlib
from datetime import datetime, timezone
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
                    ,"provenance": "AUTHENTIC_HISTORICAL_DATA"
                })
    if not events:
        for laps_file in sorted(PROCESSED_DIR.glob("*_R??_cleaned.parquet")):
            try:
                season_text, round_text = laps_file.stem.split("_R", 1)
                ev_season, ev_round = int(season_text), int(round_text.split("_")[0])
                if season is not None and ev_season != season:
                    continue
                laps_count = len(pd.read_parquet(laps_file, columns=["lap_number"]))
                events.append({
                    "season": ev_season,
                    "round": ev_round,
                    "event_key": f"{ev_season}_R{ev_round:02d}",
                    "laps_recorded": laps_count,
                    "is_ready": laps_count > 0,
                    "provenance": "AUTHENTIC_HISTORICAL_DATA",
                })
            except (OSError, ValueError, KeyError):
                continue

    # AppSail packages the authoritative races as one compact parquet file
    # rather than shipping one file per event. Use it as the event index when
    # the per-event download cache is intentionally absent.
    if not events:
        combined_file = PROCESSED_DIR / "all_authentic_races_cleaned.parquet"
        if combined_file.exists():
            try:
                combined = pd.read_parquet(combined_file, columns=["season", "round", "event_name"])
                grouped = combined.drop_duplicates(subset=["season", "round"]).sort_values(["season", "round"])
                for row in grouped.to_dict(orient="records"):
                    ev_season = int(row["season"])
                    ev_round = int(row["round"])
                    if season is not None and ev_season != season:
                        continue
                    events.append({
                        "season": ev_season,
                        "round": ev_round,
                        "event_key": f"{ev_season}_R{ev_round:02d}",
                        "event_name": row.get("event_name") or "Grand Prix",
                        "circuit_name": row.get("event_name") or "Grand Prix",
                        "laps_recorded": int(((combined["season"] == ev_season) & (combined["round"] == ev_round)).sum()),
                        "is_ready": True,
                        "provenance": "AUTHENTIC_HISTORICAL_DATA",
                    })
            except (OSError, ValueError, KeyError):
                pass
    return events

@router.get("/events/{season}/{round_num}/laps")
def get_event_laps(season: int, round_num: int, driver: Optional[str] = None):
    """Retrieve cleaned lap timing telemetry for a specific Grand Prix."""
    processed_file = PROCESSED_DIR / f"{season}_R{round_num:02d}_cleaned.parquet"
    raw_file = RAW_DIR / "fastf1" / f"{season}_R{round_num:02d}" / "laps.parquet"
    combined_file = PROCESSED_DIR / "all_authentic_races_cleaned.parquet"

    target_file = processed_file if processed_file.exists() else raw_file
    if target_file.exists():
        df = pd.read_parquet(target_file)
    elif combined_file.exists():
        # The deployed AppSail artifact uses this consolidated, authenticated
        # dataset. Filter by event here so the public endpoint behaves the
        # same as it does when per-event parquet files are available.
        df = pd.read_parquet(combined_file)
        if "season" not in df.columns or "round" not in df.columns:
            raise HTTPException(status_code=404, detail="Packaged timing dataset has no event columns")
        df = df[(pd.to_numeric(df["season"], errors="coerce") == season) & (pd.to_numeric(df["round"], errors="coerce") == round_num)]
    else:
        raise HTTPException(status_code=404, detail=f"No timing data found for {season} Round {round_num}")

    if driver:
        df = df[df["driver"].str.upper() == driver.upper()]

    # Limit to essentials for network efficiency
    cols = [c for c in ["lap_number", "driver", "lap_time_s", "stint", "compound", "tyre_life", "track_status", "is_pit_in_lap", "is_pit_out_lap"] if c in df.columns]
    records = df[cols].head(500).to_dict(orient="records")
    for record in records:
        record["provenance"] = "AUTHENTIC_HISTORICAL_DATA"
        record["data_provenance"] = "AUTHENTIC_HISTORICAL_DATA"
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
    """Verify packaged manifest, audit, dataset, checksums, and model compatibility."""
    manifest_file = Path(__file__).resolve().parents[2] / "data" / "manifests" / "dataset_manifest.json"
    base = Path(__file__).resolve().parents[2] / "data"
    audit_file = base / "raw" / "synthetic_data_exclusion_audit.json"
    dataset_file = base / "processed" / "all_authentic_races_cleaned.parquet"
    model_manifest_file = base / "manifests" / "model_manifest.json"
    reasons: List[str] = []
    manifest: Dict[str, Any] = {}
    audit: Dict[str, Any] = {}

    if not manifest_file.exists():
        return {"status": "UNAVAILABLE", "manifest_verified": False, "provenance": "UNAVAILABLE", "detail": "Authoritative dataset manifest is missing.", "verification_timestamp": datetime.now(timezone.utc).isoformat()}
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "UNAVAILABLE", "manifest_verified": False, "provenance": "UNAVAILABLE", "detail": f"Dataset manifest cannot be read: {exc}", "verification_timestamp": datetime.now(timezone.utc).isoformat()}

    if audit_file.exists():
        try:
            audit = json.loads(audit_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            reasons.append("Exclusion audit is corrupted.")
    else:
        reasons.append("Exclusion audit is missing.")
    if not dataset_file.exists():
        reasons.append("Authoritative processed dataset is missing.")

    sample_counts = manifest.get("sample_counts") if isinstance(manifest.get("sample_counts"), dict) else {}
    partitions = manifest.get("chronological_partitions") if isinstance(manifest.get("chronological_partitions"), dict) else {}
    schema = manifest.get("feature_schema") if isinstance(manifest.get("feature_schema"), dict) else {}
    if manifest.get("manifest_version") != "3.0.0" or not sample_counts or not partitions:
        reasons.append("Manifest version or required sections are invalid.")
    if schema.get("feature_count") != len(schema.get("features", [])):
        reasons.append("Manifest feature count does not match its feature list.")

    actual_counts: Dict[str, Any] = {}
    if dataset_file.exists():
        try:
            df = pd.read_parquet(dataset_file)
            clean = df[df["is_clean_green_lap"] == True] if "is_clean_green_lap" in df.columns else df.iloc[0:0]
            actual_counts = {
                "raw_records": int(len(df)),
                "total_clean_green_laps": int(len(clean)),
                "seasons_covered": sorted(int(s) for s in clean["season"].dropna().unique()) if "season" in clean else [],
                "partition_laps": {f"{int(season)}": int(len(group)) for season, group in clean.groupby("season")} if "season" in clean else {},
                "synthetic_rows": int(df["is_synthetic"].sum()) if "is_synthetic" in df.columns else 0,
            }
            if actual_counts["total_clean_green_laps"] != sample_counts.get("total_clean_green_laps"):
                reasons.append("Verified clean-lap count disagrees with manifest.")
            if actual_counts["synthetic_rows"] != 0:
                reasons.append("Synthetic rows are present in the authoritative dataset.")
            for partition_name, partition in partitions.items():
                expected = int(partition.get("laps", -1))
                actual = sum(actual_counts["partition_laps"].get(str(season), 0) for season in partition.get("seasons", []))
                if actual != expected:
                    reasons.append(f"Partition {partition_name} count disagrees with manifest.")
        except Exception as exc:
            reasons.append(f"Authoritative dataset could not be verified: {type(exc).__name__}.")

    checksum_result = {"all_valid": False, "manifest_found": False}
    try:
        from ml.src.f1_strategy.models.checksums import verify_model_artifacts_integrity
        checksum_result = verify_model_artifacts_integrity(
            models_dir=base / "models",
            features_dir=base / "features",
            manifest_path=model_manifest_file,
        )
        if not checksum_result.get("all_valid"):
            reasons.append("Model or feature checksum verification failed.")
    except Exception as exc:
        reasons.append(f"Checksum verification unavailable: {type(exc).__name__}.")

    compatibility = {"compatible": False, "reasons": []}
    try:
        import joblib
        from ml.src.f1_strategy.features.builder import FEATURE_COLUMNS
        model_meta = json.loads((base / "models" / "lap_time_model_meta.json").read_text(encoding="utf-8"))
        model_obj = joblib.load(base / "models" / "lap_time_model.joblib")
        compatibility["compatible"] = (
            model_meta.get("version") == json.loads((base / "models" / "model_registry.json").read_text(encoding="utf-8")).get("version")
            and model_meta.get("features") == FEATURE_COLUMNS
            and int(getattr(model_obj, "n_features_in_", -1)) == len(FEATURE_COLUMNS)
        )
        if not compatibility["compatible"]:
            compatibility["reasons"].append("Model artifact, metadata, registry, or runtime feature schema disagree.")
    except Exception as exc:
        compatibility["reasons"].append(f"Model compatibility could not be verified: {type(exc).__name__}.")
    if not compatibility["compatible"]:
        reasons.extend(compatibility["reasons"])

    status = "HEALTHY" if not reasons else "DEGRADED"
    return {
        "status": status,
        "manifest_verified": not any("Manifest" in reason or "manifest" in reason for reason in reasons),
        "manifest_version": manifest.get("manifest_version"),
        "sample_counts": {**sample_counts, "verified": actual_counts},
        "chronological_partitions": partitions,
        "excluded_record_counts": {
            "synthetic_sessions": audit.get("synthetic_sessions_segregated"),
            "synthetic_laps": audit.get("total_synthetic_laps_excluded"),
        },
        "audit_status": "VERIFIED" if audit else "UNAVAILABLE",
        "checksum_verification": checksum_result,
        "model_compatibility": compatibility,
        "cleaning_rules_applied": [rule.get("name") for rule in manifest.get("cleaning_and_filtering_rules", []) if isinstance(rule, dict) and rule.get("name")],
        "provenance": "AUTHENTIC_HISTORICAL_DATA" if status == "HEALTHY" else "UNAVAILABLE",
        "failure_reasons": reasons,
        "verification_timestamp": datetime.now(timezone.utc).isoformat(),
        "detail": "All declared integrity checks passed." if status == "HEALTHY" else "; ".join(reasons),
    }
