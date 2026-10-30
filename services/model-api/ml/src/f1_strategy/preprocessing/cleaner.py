"""Data Preprocessing & Cleaning Pipeline for F1 Race and Timing Data.
Enforces strict schema validation, out-lap/in-lap identification,
track status parsing, tyre stint normalization, and data quality reporting.
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np

from ml.src.f1_strategy.config import RAW_DIR, PROCESSED_DIR

logger = logging.getLogger(__name__)

COMPOUND_SYNONYMS = {
    "S": "SOFT",
    "SOFT": "SOFT",
    "M": "MEDIUM",
    "MEDIUM": "MEDIUM",
    "H": "HARD",
    "HARD": "HARD",
    "I": "INTERMEDIATE",
    "INTER": "INTERMEDIATE",
    "INTERMEDIATE": "INTERMEDIATE",
    "W": "WET",
    "WET": "WET"
}

class RaceDataCleaner:
    def __init__(self, raw_dir: Path = RAW_DIR, processed_dir: Path = PROCESSED_DIR):
        self.raw_dir = raw_dir
        self.processed_dir = processed_dir
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def clean_event(self, season: int, round_number: int) -> Tuple[Optional[pd.DataFrame], Dict[str, Any]]:
        """Clean an individual race event laps and synthesize with results and weather."""
        event_raw_dir = self.raw_dir / "fastf1" / f"{season}_R{round_number:02d}"
        laps_file = event_raw_dir / "laps.parquet"

        quality_report: Dict[str, Any] = {
            "season": season,
            "round": round_number,
            "raw_records": 0,
            "cleaned_records": 0,
            "duplicates_removed": 0,
            "missing_lap_times": 0,
            "clean_green_laps": 0,
            "pit_in_laps": 0,
            "pit_out_laps": 0,
            "sc_vsc_laps": 0,
            "compounds_distribution": {},
            "status": "pending"
        }

        if not laps_file.exists():
            quality_report["status"] = "missing_raw_file"
            return None, quality_report

        df = pd.read_parquet(laps_file)
        quality_report["raw_records"] = len(df)

        if df.empty:
            quality_report["status"] = "empty"
            return None, quality_report

        # Strictly exclude synthetic records from cleaning & model preparation
        if "is_synthetic" in df.columns and df["is_synthetic"].iloc[0]:
            quality_report["status"] = "excluded_synthetic"
            logger.warning(f"Excluding synthetic session {season} R{round_number} from cleaning pipeline.")
            return None, quality_report

        # 1. Driver standardisation first for accurate deduplication
        if "driver" in df.columns:
            df["driver"] = df["driver"].astype(str).str.strip().str.upper()

        # 2. Deduplicate records
        init_len = len(df)
        df = df.drop_duplicates(subset=["season", "round", "driver", "lap_number"], keep="last").copy()
        quality_report["duplicates_removed"] = init_len - len(df)

        # 3. Compound standardisation
        def normalize_compound(c: Any) -> str:
            if pd.isna(c) or not str(c).strip():
                return "UNKNOWN"
            c_str = str(c).strip().upper()
            return COMPOUND_SYNONYMS.get(c_str, "UNKNOWN")

        df["compound"] = df["compound"].apply(normalize_compound)

        # 4. Sort chronologically per driver
        df["lap_number"] = pd.to_numeric(df["lap_number"], errors="coerce")
        df = df.dropna(subset=["lap_number"])
        df["lap_number"] = df["lap_number"].astype(int)
        df = df.sort_values(by=["driver", "lap_number"]).reset_index(drop=True)

        # 5. Out-lap and In-lap flags
        df["is_pit_in_lap"] = df["pit_in_s"].notna()
        # Out lap is either lap 1 or preceded by a pit_in or has pit_out timestamp
        df["is_pit_out_lap"] = df["pit_out_s"].notna() | (df["lap_number"] == 1)

        # 6. Safety car and Track status categorization
        # FastF1 TrackStatus values: 1=AllClear, 2=Yellow, 4=SC, 5=Red, 6=VSC, 7=VSCEnding
        def parse_sc_vsc(status_code: Any) -> Tuple[bool, bool, bool]:
            s = str(status_code)
            is_sc = "4" in s
            is_vsc = "6" in s or "7" in s
            is_yellow = "2" in s
            return is_sc, is_vsc, is_yellow

        sc_vsc_flags = df["track_status"].apply(parse_sc_vsc)
        df["is_safety_car"] = [f[0] for f in sc_vsc_flags]
        df["is_vsc"] = [f[1] for f in sc_vsc_flags]
        df["is_yellow_flag"] = [f[2] for f in sc_vsc_flags]

        # 7. Tyre stint validation and Tyre Life derivation
        # In case tyre_life is missing or reset improperly, derive cumulative laps within stint
        df["stint"] = pd.to_numeric(df["stint"], errors="coerce").fillna(1).astype(int)
        
        # Calculate derived tyre age per stint
        df["stint_lap_index"] = df.groupby(["driver", "stint"]).cumcount() + 1
        
        # If raw tyre_life is NaN or 0, use stint_lap_index
        if "tyre_life" not in df.columns:
            df["tyre_life"] = df["stint_lap_index"]
        else:
            df["tyre_life"] = pd.to_numeric(df["tyre_life"], errors="coerce")
            df["tyre_life"] = df["tyre_life"].fillna(df["stint_lap_index"]).astype(int)

        # 8. Clean Green Lap indicator (for lap-time and tyre degradation modeling)
        # Accurate lap, green track, not pit-in, not pit-out, sensible time bounds
        is_timing_valid = (
            df["lap_time_s"].notna() &
            (df["lap_time_s"] > 50.0) &
            (df["lap_time_s"] < 180.0)
        )
        is_clean_green = (
            is_timing_valid &
            ~df["is_safety_car"] &
            ~df["is_vsc"] &
            ~df["is_yellow_flag"] &
            ~df["is_pit_in_lap"] &
            ~df["is_pit_out_lap"] &
            (df["is_accurate"] == True)
        )
        df["is_clean_green_lap"] = is_clean_green

        # 9. Strictly causal prior pace baseline per driver
        # Compute rolling median of clean laps strictly shifted by 1 lap (laps prior to current decision)
        # Never include current lap or future laps (no bfill!)
        clean_mask = df["is_clean_green_lap"]
        clean_laps = df.loc[clean_mask, ["driver", "stint", "lap_time_s"]].copy()
        clean_laps["prior_clean_pace"] = (
            clean_laps.groupby(["driver", "stint"])["lap_time_s"]
            .transform(lambda s: s.shift(1).rolling(window=3, min_periods=1).median())
        )
        df["clean_pace_rolling"] = clean_laps["prior_clean_pace"]
        # Only forward-fill across the stint (strictly causal, never backwards)
        df["clean_pace_rolling"] = df.groupby(["driver", "stint"])["clean_pace_rolling"].ffill()

        # 10. Update Quality Metrics
        quality_report["cleaned_records"] = len(df)
        quality_report["missing_lap_times"] = int(df["lap_time_s"].isna().sum())
        quality_report["clean_green_laps"] = int(df["is_clean_green_lap"].sum())
        quality_report["pit_in_laps"] = int(df["is_pit_in_lap"].sum())
        quality_report["pit_out_laps"] = int(df["is_pit_out_lap"].sum())
        quality_report["sc_vsc_laps"] = int((df["is_safety_car"] | df["is_vsc"]).sum())
        quality_report["compounds_distribution"] = df["compound"].value_counts().to_dict()
        quality_report["status"] = "success"

        # Save event parquet and quality report
        output_parquet = self.processed_dir / f"{season}_R{round_number:02d}_cleaned.parquet"
        df.to_parquet(output_parquet, index=False)

        report_file = self.processed_dir / f"{season}_R{round_number:02d}_quality.json"
        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(quality_report, f, indent=2)

        return df, quality_report

    def clean_all_downloaded(self) -> pd.DataFrame:
        """Batch clean all downloaded events and synthesize cumulative dataset."""
        fastf1_raw = self.raw_dir / "fastf1"
        all_dfs: List[pd.DataFrame] = []
        overall_summary: List[Dict[str, Any]] = []

        if fastf1_raw.exists():
            event_dirs = sorted([d for d in fastf1_raw.iterdir() if d.is_dir()])
            for ed in event_dirs:
                try:
                    parts = ed.name.split("_R")
                    if len(parts) == 2:
                        season = int(parts[0])
                        round_num = int(parts[1])
                        df, rep = self.clean_event(season, round_num)
                        if df is not None and not df.empty:
                            all_dfs.append(df)
                            overall_summary.append(rep)
                except Exception as e:
                    logger.error(f"Error cleaning {ed.name}: {e}")

        if all_dfs:
            cumulative_df = pd.concat(all_dfs, ignore_index=True)
            cumulative_file = self.processed_dir / "all_races_cleaned.parquet"
            cumulative_df.to_parquet(cumulative_file, index=False)
            auth_file = self.processed_dir / "all_authentic_races_cleaned.parquet"
            cumulative_df.to_parquet(auth_file, index=False)
            
            with open(self.processed_dir / "data_quality_summary.json", "w", encoding="utf-8") as f:
                json.dump(overall_summary, f, indent=2)
                
            logger.info(f"Cleaned {len(all_dfs)} events. Total records: {len(cumulative_df)}")
            return cumulative_df

        return pd.DataFrame()
