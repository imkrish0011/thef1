"""Feature Engineering Pipeline for F1 Strategy & Lap Time Modeling.
Enforces strict chronological feature generation with zero future-data leakage.
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np

from ml.src.f1_strategy.config import PROCESSED_DIR, FEATURES_DIR, CIRCUIT_DATABASE

logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    "circuit_encoded",
    "driver_encoded",
    "team_encoded",
    "compound_encoded",
    "reg_era_encoded",
    "lap_number",
    "tyre_life",
    "stint",
    "clean_pace_rolling",
    "fuel_penalty_s",
    "air_temp",
    "track_temp",
    "rainfall"
]

TARGET_COLUMN = "lap_time_s"

class FeatureBuilder:
    def __init__(self, processed_dir: Path = PROCESSED_DIR, features_dir: Path = FEATURES_DIR):
        self.processed_dir = processed_dir
        self.features_dir = features_dir
        self.features_dir.mkdir(parents=True, exist_ok=True)
        self.mappings: Dict[str, Dict[str, int]] = {
            "driver": {},
            "team": {},
            "compound": {"SOFT": 0, "MEDIUM": 1, "HARD": 2, "INTERMEDIATE": 3, "WET": 4, "UNKNOWN": 5},
            "circuit": {}
        }
        self.mappings_file = self.features_dir / "categorical_mappings.json"
        self._load_mappings()

    def _load_mappings(self) -> None:
        if self.mappings_file.exists():
            try:
                with open(self.mappings_file, "r", encoding="utf-8") as f:
                    self.mappings = json.load(f)
            except Exception:
                pass

    def _save_mappings(self) -> None:
        with open(self.mappings_file, "w", encoding="utf-8") as f:
            json.dump(self.mappings, f, indent=2)

    def fit_mappings(self, df: pd.DataFrame) -> None:
        """Create categorical integer encodings from historical data."""
        if "driver" in df.columns:
            unique_drivers = sorted(df["driver"].dropna().unique())
            self.mappings["driver"] = {d: i for i, d in enumerate(unique_drivers)}

        if "team" in df.columns:
            unique_teams = sorted(df["team"].dropna().unique())
            self.mappings["team"] = {t: i for i, t in enumerate(unique_teams)}

        if "event_name" in df.columns:
            unique_circuits = sorted(df["event_name"].dropna().unique())
            self.mappings["circuit"] = {str(c): i for i, c in enumerate(unique_circuits)}
        elif "circuit" in df.columns:
            unique_circuits = sorted(df["circuit"].dropna().unique())
            self.mappings["circuit"] = {str(c): i for i, c in enumerate(unique_circuits)}
        elif "circuit_id" in df.columns:
            unique_circuits = sorted(df["circuit_id"].dropna().unique())
            self.mappings["circuit"] = {str(c): i for i, c in enumerate(unique_circuits)}
        elif "round" in df.columns:
            unique_circuits = sorted(df["round"].dropna().astype(str).unique())
            self.mappings["circuit"] = {str(c): i for i, c in enumerate(unique_circuits)}

        self._save_mappings()

    def transform(self, df: pd.DataFrame, is_training: bool = False) -> pd.DataFrame:
        """Transform cleaned race data into model-ready features.
        Guarantees:
        - No future data leakage (strictly causal metrics).
        - Consistent categorical encodings with fallback for unknown categories.
        - Physical fuel burn estimation.
        """
        data = df.copy()

        # Categorical mappings with fallback to -1 or mode
        data["driver_encoded"] = data["driver"].map(self.mappings.get("driver", {})).fillna(-1).astype(int)
        data["team_encoded"] = data["team"].map(self.mappings.get("team", {})).fillna(-1).astype(int)
        data["compound_encoded"] = data["compound"].map(self.mappings.get("compound", {})).fillna(5).astype(int)
        
        if "event_name" in data.columns:
            circuit_col = "event_name"
        elif "circuit" in data.columns:
            circuit_col = "circuit"
        elif "circuit_id" in data.columns:
            circuit_col = "circuit_id"
        else:
            circuit_col = "round"
            data["circuit"] = data["round"].astype(str)
        
        circuit_mapping = self.mappings.get("circuit", {})
        data["circuit_encoded"] = data[circuit_col].map(circuit_mapping).fillna(-1).astype(int)

        # Technical Regulation Era encoding (2014-2021=0, 2022-2025=1, 2026+=2)
        era_map = {"turbo_hybrid_13in": 0, "ground_effect_18in": 1, "active_aero_2026": 2}
        if "reg_era" in data.columns:
            data["reg_era_encoded"] = data["reg_era"].map(era_map).fillna(1).astype(int)
        elif "season" in data.columns:
            data["reg_era_encoded"] = data["season"].apply(
                lambda s: 2 if s >= 2026 else (1 if s >= 2022 else 0)
            ).astype(int)
        else:
            data["reg_era_encoded"] = 1

        # 1. Fuel burn effect: In F1, cars start with ~100-110kg fuel and burn ~1.8kg/lap.
        # 10kg fuel is roughly ~0.33s per lap penalty.
        # Assuming ~55 lap average race:
        # lap 1 has maximum fuel penalty (~1.8 - 2.0s), lap 55 has ~0.0s penalty.
        total_laps = data["lap_number"].max() if not data.empty and data["lap_number"].max() > 0 else 55
        data["fuel_penalty_s"] = np.maximum(0.0, (total_laps - data["lap_number"]) * 0.035)

        # 2. Weather fallbacks (ambient defaults if missing)
        if "air_temp" not in data.columns or data["air_temp"].isna().all():
            data["air_temp"] = 25.0
        else:
            data["air_temp"] = pd.to_numeric(data["air_temp"], errors="coerce").fillna(25.0)

        if "track_temp" not in data.columns or data["track_temp"].isna().all():
            data["track_temp"] = data["air_temp"] + 8.0
        else:
            data["track_temp"] = pd.to_numeric(data["track_temp"], errors="coerce").fillna(data["air_temp"] + 8.0)

        if "rainfall" not in data.columns:
            data["rainfall"] = 0
        else:
            data["rainfall"] = data["rainfall"].astype(int)

        # 3. Clean pace rolling: strictly causal; fallback to circuit baseline (NEVER use target lap_time_s)
        circ_key = data[circuit_col].astype(str).str.lower()
        circuit_baseline = circ_key.map(lambda c: CIRCUIT_DATABASE.get(c, {}).get("base_laptime", 90.0)).fillna(90.0)
        if "clean_pace_rolling" not in data.columns:
            data["clean_pace_rolling"] = circuit_baseline
        else:
            data["clean_pace_rolling"] = data["clean_pace_rolling"].fillna(circuit_baseline)

        # 4. Fill tyre life and stint
        data["tyre_life"] = pd.to_numeric(data["tyre_life"], errors="coerce").fillna(1).astype(int)
        data["stint"] = pd.to_numeric(data["stint"], errors="coerce").fillna(1).astype(int)

        return data

    def prepare_dataset(
        self,
        df: pd.DataFrame,
        filter_clean_laps: bool = True
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """Prepare X feature matrix and y target series."""
        if filter_clean_laps and "is_clean_green_lap" in df.columns:
            data = df[df["is_clean_green_lap"] == True].copy()
        else:
            data = df.copy()

        # Drop any records with null target
        data = data.dropna(subset=[TARGET_COLUMN])
        data = data[(data[TARGET_COLUMN] > 50.0) & (data[TARGET_COLUMN] < 180.0)]

        data_transformed = self.transform(data)

        X = data_transformed[FEATURE_COLUMNS]
        y = data_transformed[TARGET_COLUMN]

        return X, y
