"""Feature Engineering Pipeline for F1 Strategy & Lap Time Modeling.
Enforces strict chronological feature generation with zero future-data leakage.
Guarantees training and inference parity:
- Categorical mappings and metadata are fitted strictly on training data.
- Held-out validation and test data are never used for fitting mappings.
- Incompatible feature schemas are explicitly rejected.
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Set
import pandas as pd
import numpy as np

from ml.src.f1_strategy.config import PROCESSED_DIR, FEATURES_DIR, CIRCUIT_DATABASE

logger = logging.getLogger(__name__)

FEATURE_COLUMNS: List[str] = [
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

REQUIRED_INFERENCE_COLUMNS: Set[str] = {
    "compound",
    "lap_number",
    "tyre_life"
}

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
        self.fitted_on_seasons: List[int] = []
        self.mappings_file = self.features_dir / "categorical_mappings.json"
        self._load_mappings()

    def _load_mappings(self) -> None:
        if self.mappings_file.exists():
            try:
                with open(self.mappings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.mappings = data.get("mappings", data)
                    self.fitted_on_seasons = data.get("fitted_on_seasons", [])
            except Exception as e:
                logger.warning(f"Could not load mappings from {self.mappings_file}: {e}")

    def _save_mappings(self) -> None:
        with open(self.mappings_file, "w", encoding="utf-8") as f:
            json.dump({
                "mappings": self.mappings,
                "fitted_on_seasons": self.fitted_on_seasons,
                "feature_columns": FEATURE_COLUMNS,
                "target_column": TARGET_COLUMN
            }, f, indent=2)

    def create_causal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create strictly causal rolling features using shift(1).
        Guarantees zero future data leakage.
        """
        data = df.copy()
        if "lap_time_s" in data.columns and "lap_number" in data.columns:
            data = data.sort_values("lap_number")
            prior_laps = data["lap_time_s"].shift(1)
            data["clean_pace_rolling"] = prior_laps.rolling(window=3, min_periods=1).mean()
        return data

    def validate_schema(self, df: pd.DataFrame) -> None:
        """Validate that input DataFrame meets the minimum required schema.
        Raises ValueError if required columns are missing.
        """
        missing = [col for col in REQUIRED_INFERENCE_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"Incompatible feature schema: missing required columns {missing}. Required columns: {REQUIRED_INFERENCE_COLUMNS}")

        # Check circuit representation exists
        has_circuit = any(c in df.columns for c in ["circuit", "event_name", "circuit_id", "round"])
        if not has_circuit:
            raise ValueError("Incompatible feature schema: no circuit identifier found (expected one of 'circuit', 'event_name', 'circuit_id', 'round').")

    def fit_mappings(self, train_df: pd.DataFrame, train_seasons: Optional[List[int]] = None) -> None:
        """Create categorical integer encodings strictly from training partition data.
        NEVER pass validation, test, or forward data to this function.
        """
        if train_df.empty:
            raise ValueError("Cannot fit mappings on an empty training partition.")

        data = train_df.copy()

        # If train_seasons specified, verify no out-of-scope seasons leak into training mappings
        if train_seasons is not None and "season" in data.columns:
            data = data[data["season"].isin(train_seasons)].copy()
            self.fitted_on_seasons = sorted(list(train_seasons))
        elif "season" in data.columns:
            self.fitted_on_seasons = sorted([int(s) for s in data["season"].dropna().unique()])

        if "driver" in data.columns:
            unique_drivers = sorted([str(d).upper() for d in data["driver"].dropna().unique()])
            self.mappings["driver"] = {d: i for i, d in enumerate(unique_drivers)}

        if "team" in data.columns:
            unique_teams = sorted([str(t) for t in data["team"].dropna().unique()])
            self.mappings["team"] = {t: i for i, t in enumerate(unique_teams)}

        # Standardize circuit column
        circuit_col = None
        for cand in ["event_name", "circuit", "circuit_id", "round"]:
            if cand in data.columns:
                circuit_col = cand
                break

        if circuit_col:
            unique_circuits = sorted([str(c) for c in data[circuit_col].dropna().unique()])
            self.mappings["circuit"] = {str(c): i for i, c in enumerate(unique_circuits)}

        self._save_mappings()
        logger.info(f"Fitted categorical mappings on {len(data)} training records across seasons {self.fitted_on_seasons}.")

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform cleaned race data into model-ready features.
        Guarantees:
        - Rejects incompatible feature schemas.
        - Strict causality with zero future leakage.
        - Consistent categorical encodings with deterministic fallback (-1 / unknown).
        """
        self.validate_schema(df)
        data = df.copy()

        # 1. Driver, Team, Compound Categorical Encodings
        driver_col = data["driver"].astype(str).str.upper() if "driver" in data.columns else pd.Series(["UNKNOWN"] * len(data), index=data.index)
        data["driver_encoded"] = driver_col.map(self.mappings.get("driver", {})).fillna(-1).astype(int)

        team_col = data["team"].astype(str) if "team" in data.columns else pd.Series(["UNKNOWN"] * len(data), index=data.index)
        data["team_encoded"] = team_col.map(self.mappings.get("team", {})).fillna(-1).astype(int)

        compound_col = data["compound"].astype(str).str.upper()
        data["compound_encoded"] = compound_col.map(self.mappings.get("compound", {})).fillna(5).astype(int)

        # 2. Circuit Encoding
        circuit_col = None
        for cand in ["event_name", "circuit", "circuit_id", "round"]:
            if cand in data.columns:
                circuit_col = cand
                break
        
        circuit_mapping = self.mappings.get("circuit", {})
        data["circuit_encoded"] = data[circuit_col].astype(str).map(circuit_mapping).fillna(-1).astype(int)

        # 3. Technical Regulation Era (2014-2021=0 turbo hybrid, 2022-2025=1 ground effect, 2026+=2 active aero)
        era_map = {"turbo_hybrid_13in": 0, "ground_effect_18in": 1, "active_aero_2026": 2}
        if "reg_era" in data.columns:
            data["reg_era_encoded"] = data["reg_era"].map(era_map).fillna(1).astype(int)
        elif "season" in data.columns:
            data["reg_era_encoded"] = data["season"].apply(
                lambda s: 2 if s >= 2026 else (1 if s >= 2022 else 0)
            ).astype(int)
        else:
            data["reg_era_encoded"] = 1

        # 4. Physical Fuel Penalty: Cars burn ~1.8kg/lap fuel.
        # Max penalty at lap 1 (~1.9s), decaying to 0s at race finish.
        total_laps = data["lap_number"].max() if not data.empty and data["lap_number"].max() > 0 else 55
        data["fuel_penalty_s"] = np.maximum(0.0, (total_laps - data["lap_number"]) * 0.035)

        # 5. Weather Features with Physical Ambient Defaults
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
            data["rainfall"] = pd.to_numeric(data["rainfall"], errors="coerce").fillna(0).astype(int)

        # 6. Clean Pace Rolling: strictly causal; fallback to circuit baseline
        circ_key = data[circuit_col].astype(str).str.lower()
        circuit_baseline = circ_key.map(lambda c: CIRCUIT_DATABASE.get(c, {}).get("base_laptime", 90.0)).fillna(90.0)
        if "clean_pace_rolling" not in data.columns:
            data["clean_pace_rolling"] = circuit_baseline
        else:
            data["clean_pace_rolling"] = data["clean_pace_rolling"].fillna(circuit_baseline)

        # 7. Tyre life and stint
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

        # Drop any records with null or extreme outlier targets (sub-50s or >180s)
        data = data.dropna(subset=[TARGET_COLUMN])
        data = data[(data[TARGET_COLUMN] > 50.0) & (data[TARGET_COLUMN] < 180.0)]

        data_transformed = self.transform(data)

        X = data_transformed[FEATURE_COLUMNS]
        y = data_transformed[TARGET_COLUMN]

        return X, y
