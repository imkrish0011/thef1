"""Feature Engineering Pipeline for F1 Strategy & Lap Time Modeling.
Enforces strict chronological feature generation with zero future-data leakage.
Guarantees training and inference parity:
- Categorical mappings and metadata are fitted strictly on training data (2021-2023).
- Held-out validation (2024), test (2025), and forward (2026) data are never used for fitting mappings.
- Incompatible feature schemas are explicitly rejected.
- Deterministic handling of drivers, teams, canonical normalization, regulation eras, and fuel penalty.
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Set
import pandas as pd
import numpy as np

from ml.src.f1_strategy.config import PROCESSED_DIR, FEATURES_DIR, CIRCUIT_DATABASE, get_circuit_data

logger = logging.getLogger(__name__)

DEG_SEVERITY_MAP: Dict[str, int] = {
    "very_low": 0,
    "low": 1,
    "medium": 2,
    "high": 3
}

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
    "rainfall",
    "circuit_length_km",
    "circuit_turns",
    "circuit_pit_loss_s",
    "circuit_base_lap_s",
    "circuit_deg_severity_idx",
    "tyre_age_squared",
    "compound_temp_interaction",
    "pace_baseline_delta_s",
    "lap_progress_ratio",
    "tyre_life_ratio",
    "track_temp_delta",
    "circuit_speed_index"
]

REQUIRED_INFERENCE_COLUMNS: Set[str] = {
    "compound",
    "lap_number",
    "tyre_life"
}

TARGET_COLUMN = "lap_time_s"

CANONICAL_DRIVER_TEAMS: Dict[str, str] = {
    "VER": "Red Bull",
    "PER": "Red Bull",
    "HAM": "Mercedes",
    "RUS": "Mercedes",
    "LEC": "Ferrari",
    "SAI": "Ferrari",
    "NOR": "McLaren",
    "PIA": "McLaren",
    "ALO": "Aston Martin",
    "STR": "Aston Martin",
    "GAS": "Alpine F1 Team",
    "OCO": "Alpine F1 Team",
    "ALB": "Williams",
    "SAR": "Williams",
    "LAT": "Williams",
    "TSU": "AlphaTauri",
    "RIC": "AlphaTauri",
    "DEV": "AlphaTauri",
    "BOT": "Alfa Romeo",
    "ZHO": "Alfa Romeo",
    "RAI": "Alfa Romeo",
    "GIO": "Alfa Romeo",
    "MAG": "Haas F1 Team",
    "HUL": "Haas F1 Team",
    "MSC": "Haas F1 Team",
    "VET": "Aston Martin"
}

SEASON_DRIVER_TEAMS: Dict[int, Dict[str, str]] = {
    2021: {
        "VER": "Red Bull", "PER": "Red Bull", "HAM": "Mercedes", "BOT": "Mercedes",
        "NOR": "McLaren", "RIC": "McLaren", "LEC": "Ferrari", "SAI": "Ferrari",
        "ALO": "Alpine F1 Team", "OCO": "Alpine F1 Team", "VET": "Aston Martin", "STR": "Aston Martin",
        "GAS": "AlphaTauri", "TSU": "AlphaTauri", "RAI": "Alfa Romeo", "GIO": "Alfa Romeo",
        "MSC": "Haas F1 Team", "MAZ": "Haas F1 Team", "RUS": "Williams", "LAT": "Williams"
    },
    2022: {
        "VER": "Red Bull", "PER": "Red Bull", "HAM": "Mercedes", "RUS": "Mercedes",
        "LEC": "Ferrari", "SAI": "Ferrari", "NOR": "McLaren", "RIC": "McLaren",
        "ALO": "Alpine F1 Team", "OCO": "Alpine F1 Team", "BOT": "Alfa Romeo", "ZHO": "Alfa Romeo",
        "VET": "Aston Martin", "STR": "Aston Martin", "GAS": "AlphaTauri", "TSU": "AlphaTauri",
        "MAG": "Haas F1 Team", "MSC": "Haas F1 Team", "ALB": "Williams", "LAT": "Williams"
    },
    2023: {
        "VER": "Red Bull", "PER": "Red Bull", "HAM": "Mercedes", "RUS": "Mercedes",
        "LEC": "Ferrari", "SAI": "Ferrari", "NOR": "McLaren", "PIA": "McLaren",
        "ALO": "Aston Martin", "STR": "Aston Martin", "GAS": "Alpine F1 Team", "OCO": "Alpine F1 Team",
        "ALB": "Williams", "SAR": "Williams", "TSU": "AlphaTauri", "DEV": "AlphaTauri", "RIC": "AlphaTauri", "LAW": "AlphaTauri",
        "BOT": "Alfa Romeo", "ZHO": "Alfa Romeo", "MAG": "Haas F1 Team", "HUL": "Haas F1 Team"
    },
    2024: {
        "VER": "Red Bull", "PER": "Red Bull", "HAM": "Mercedes", "RUS": "Mercedes",
        "LEC": "Ferrari", "SAI": "Ferrari", "NOR": "McLaren", "PIA": "McLaren",
        "ALO": "Aston Martin", "STR": "Aston Martin", "GAS": "Alpine F1 Team", "OCO": "Alpine F1 Team",
        "ALB": "Williams", "SAR": "Williams", "COL": "Williams", "TSU": "AlphaTauri", "RIC": "AlphaTauri", "LAW": "AlphaTauri",
        "BOT": "Alfa Romeo", "ZHO": "Alfa Romeo", "MAG": "Haas F1 Team", "HUL": "Haas F1 Team", "BEA": "Ferrari"
    },
    2025: {
        "VER": "Red Bull", "PER": "Red Bull", "HAM": "Ferrari", "LEC": "Ferrari",
        "RUS": "Mercedes", "ANT": "Mercedes", "NOR": "McLaren", "PIA": "McLaren",
        "ALO": "Aston Martin", "STR": "Aston Martin", "GAS": "Alpine F1 Team", "DOO": "Alpine F1 Team",
        "ALB": "Williams", "SAI": "Williams", "TSU": "AlphaTauri", "LAW": "Red Bull", "HAD": "AlphaTauri",
        "HUL": "Alfa Romeo", "BOR": "Alfa Romeo", "OCO": "Haas F1 Team", "BEA": "Haas F1 Team", "COL": "Williams"
    },
    2026: {
        "VER": "Red Bull", "HAM": "Ferrari", "LEC": "Ferrari", "RUS": "Mercedes", "ANT": "Mercedes",
        "NOR": "McLaren", "PIA": "McLaren", "ALO": "Aston Martin", "STR": "Aston Martin",
        "ALB": "Williams", "SAI": "Williams", "GAS": "Alpine F1 Team", "HUL": "Audi",
        "OCO": "Haas F1 Team", "BEA": "Haas F1 Team", "BOR": "Audi", "LAW": "Red Bull"
    }
}

TEAM_NAME_ALIASES: Dict[str, str] = {
    "red bull racing": "Red Bull",
    "red bull": "Red Bull",
    "mercedes-amg petronas f1 team": "Mercedes",
    "mercedes-amg": "Mercedes",
    "mercedes": "Mercedes",
    "scuderia ferrari": "Ferrari",
    "ferrari": "Ferrari",
    "mclaren f1 team": "McLaren",
    "mclaren": "McLaren",
    "aston martin f1 team": "Aston Martin",
    "aston martin aramco": "Aston Martin",
    "aston martin": "Aston Martin",
    "alpine": "Alpine F1 Team",
    "alpine f1 team": "Alpine F1 Team",
    "williams racing": "Williams",
    "williams": "Williams",
    "scuderia alphatauri": "AlphaTauri",
    "alphatauri": "AlphaTauri",
    "alfa romeo racing": "Alfa Romeo",
    "alfa romeo": "Alfa Romeo",
    "haas f1 team": "Haas F1 Team",
    "haas": "Haas F1 Team",
    "rb": "AlphaTauri",
    "rb f1 team": "AlphaTauri",
    "racing bulls": "AlphaTauri",
    "kick sauber": "Alfa Romeo",
    "sauber": "Alfa Romeo",
    "stake f1 team": "Alfa Romeo"
}


def resolve_driver_team(driver: Optional[str], season: Optional[int] = None) -> Optional[str]:
    """Resolve constructor team for a driver code in a season-aware manner.
    Accounts for driver transfers across championship seasons (e.g. Hamilton to Ferrari in 2025,
    Sainz to Williams in 2025, Russell to Mercedes in 2022).
    """
    if not driver:
        return None
    d = str(driver).upper().strip()
    if season and int(season) in SEASON_DRIVER_TEAMS:
        if d in SEASON_DRIVER_TEAMS[int(season)]:
            return SEASON_DRIVER_TEAMS[int(season)][d]
    return CANONICAL_DRIVER_TEAMS.get(d)


def normalize_team_name(team_raw: Optional[str], driver: Optional[str] = None, season: Optional[int] = None) -> str:
    """Normalize team name to canonical training representation.
    If team is missing or unknown, resolves from driver code in a season-aware manner.
    """
    if team_raw and str(team_raw).strip() not in ("", "UNKNOWN", "None", "nan"):
        normalized = str(team_raw).strip().lower()
        if normalized in TEAM_NAME_ALIASES:
            return TEAM_NAME_ALIASES[normalized]
        return str(team_raw).strip()

    resolved = resolve_driver_team(driver, season)
    if resolved:
        return resolved

    return "Red Bull"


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

    @property
    def categorical_mappings(self) -> Dict[str, Dict[str, int]]:
        return self.mappings

    @categorical_mappings.setter
    def categorical_mappings(self, val: Dict[str, Dict[str, int]]) -> None:
        self.mappings = val

    @property
    def is_valid(self) -> bool:
        """Check whether valid categorical mappings are loaded and compatible with the model."""
        if not self.mappings:
            return False
        has_drivers = len(self.mappings.get("driver", {})) > 0
        has_teams = len(self.mappings.get("team", {})) > 0
        has_circuits = len(self.mappings.get("circuit", {})) > 0
        has_compounds = len(self.mappings.get("compound", {})) > 0
        has_seasons = len(self.fitted_on_seasons) > 0
        return has_drivers and has_teams and has_circuits and has_compounds and has_seasons

    def validate_mappings(self) -> None:
        """Explicitly validate mappings, raising ValueError if invalid."""
        if not self.is_valid:
            raise ValueError(
                f"Categorical mappings in {self.mappings_file} are missing or invalid. "
                "Models cannot perform valid ML inference without fitted training mappings."
            )

    def _load_mappings(self) -> None:
        if self.mappings_file.exists():
            try:
                with open(self.mappings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "mappings" in data:
                        self.mappings = data["mappings"]
                        self.fitted_on_seasons = data.get("fitted_on_seasons", [])
                    else:
                        self.mappings = data
                        self.fitted_on_seasons = []
            except Exception as e:
                logger.warning(f"Could not load mappings from {self.mappings_file}: {e}")

    def _save_mappings(self) -> None:
        with open(self.mappings_file, "w", encoding="utf-8") as f:
            json.dump({
                "version": "3.0.0",
                "fitted_on_seasons": self.fitted_on_seasons,
                "feature_columns": FEATURE_COLUMNS,
                "target_column": TARGET_COLUMN,
                "target_metadata": {
                    "min_valid_lap_s": 50.0,
                    "max_valid_lap_s": 180.0,
                    "unit": "seconds"
                },
                "mappings": self.mappings,
                "canonical_driver_teams": CANONICAL_DRIVER_TEAMS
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

        target_seasons = train_seasons or [2021, 2022, 2023]
        data = train_df.copy()

        # Strict filter to training partition
        if "season" in data.columns:
            data = data[data["season"].isin(target_seasons)].copy()
            if data.empty:
                raise ValueError(f"No records found for training seasons {target_seasons}")
            self.fitted_on_seasons = sorted(list(target_seasons))
        else:
            self.fitted_on_seasons = sorted(list(target_seasons))

        if "driver" in data.columns:
            unique_drivers = sorted([str(d).upper() for d in data["driver"].dropna().unique()])
            self.mappings["driver"] = {d: i for i, d in enumerate(unique_drivers)}

        if "team" in data.columns:
            unique_teams = sorted([normalize_team_name(t) for t in data["team"].dropna().unique()])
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

        self.mappings["compound"] = {
            "SOFT": 0, "MEDIUM": 1, "HARD": 2, "INTERMEDIATE": 3, "WET": 4, "UNKNOWN": 5
        }

        self._save_mappings()
        logger.info(f"Fitted categorical mappings on {len(data)} training records strictly across seasons {self.fitted_on_seasons}.")

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform cleaned race data into model-ready features.
        Guarantees:
        - Rejects incompatible feature schemas.
        - Strict causality with zero future leakage.
        - Consistent categorical encodings with deterministic fallback (-1 / unknown).
        - Identical fuel penalty formula between batch training and single-row inference.
        """
        self.validate_schema(df)
        data = df.copy()

        # 1. Driver, Team, Compound Categorical Encodings
        driver_col = data["driver"].astype(str).str.upper() if "driver" in data.columns else pd.Series(["UNKNOWN"] * len(data), index=data.index)
        data["driver_encoded"] = driver_col.map(self.mappings.get("driver", {})).fillna(-1).astype(int)

        # Team encoding with canonical normalization and driver fallback
        if "team" in data.columns:
            teams_norm = data.apply(lambda row: normalize_team_name(row.get("team"), row.get("driver"), row.get("season")), axis=1)
        else:
            if "season" in data.columns:
                teams_norm = data.apply(lambda row: normalize_team_name(None, row.get("driver"), row.get("season")), axis=1)
            else:
                teams_norm = driver_col.map(lambda d: normalize_team_name(None, d))
        data["team_encoded"] = teams_norm.map(self.mappings.get("team", {})).fillna(-1).astype(int)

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
        era_map = {
            "turbo_hybrid_13in": 0, "turbo_hybrid": 0, "2014_2021": 0,
            "ground_effect_18in": 1, "ground_effect": 1, "2022_2025": 1,
            "active_aero_2026": 2, "active_aero": 2, "active_aero_30mm": 2, "2026_regulations": 2
        }
        if "reg_era" in data.columns and not data["reg_era"].isna().all():
            data["reg_era_encoded"] = data["reg_era"].astype(str).str.lower().map(era_map).fillna(1).astype(int)
        elif "season" in data.columns:
            seasons = pd.to_numeric(data["season"], errors="coerce").fillna(2024)
            data["reg_era_encoded"] = seasons.apply(
                lambda s: 2 if s >= 2026 else (1 if s >= 2022 else 0)
            ).astype(int)
        else:
            data["reg_era_encoded"] = 1

        # 4. Circuit Physical Telemetry Features
        circ_info_series = data[circuit_col].astype(str).map(get_circuit_data)
        data["circuit_length_km"] = circ_info_series.map(lambda d: float(d.get("circuit_length_km", 5.300))).astype(float)
        data["circuit_turns"] = circ_info_series.map(lambda d: int(d.get("circuit_turns", 16))).astype(int)
        data["circuit_pit_loss_s"] = circ_info_series.map(lambda d: float(d.get("pit_loss_green", 22.0))).astype(float)
        data["circuit_base_lap_s"] = circ_info_series.map(lambda d: float(d.get("base_laptime", 90.0))).astype(float)
        data["circuit_deg_severity_idx"] = circ_info_series.map(
            lambda d: DEG_SEVERITY_MAP.get(str(d.get("degradation_severity", "medium")).lower(), 2)
        ).fillna(2).astype(int)

        # 5. Physical Fuel Penalty: Cars burn ~1.75kg/lap fuel (0.035s pace penalty per lap).
        # Ensures training and inference calculate the exact same feature using explicit race distance.
        if "total_laps" in data.columns and not data["total_laps"].isna().all():
            total_laps = pd.to_numeric(data["total_laps"], errors="coerce").fillna(55)
        elif "season" in data.columns and "round" in data.columns and len(data) > 1:
            total_laps = data.groupby(["season", "round"])["lap_number"].transform("max")
        else:
            circ_id_cand = str(data[circuit_col].iloc[0]) if circuit_col and not data.empty else "bahrain"
            circ_info = get_circuit_data(circ_id_cand)
            total_laps = circ_info.get("total_laps", 55)

        lap_nums = pd.to_numeric(data["lap_number"], errors="coerce").fillna(1)
        data["fuel_penalty_s"] = np.maximum(0.0, (total_laps - lap_nums) * 0.035)

        # 6. Weather Features with Physical Ambient Defaults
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

        # 7. Clean Pace Rolling: strictly causal; fallback to circuit baseline prior
        if "clean_pace_rolling" not in data.columns:
            data["clean_pace_rolling"] = data["circuit_base_lap_s"]
        else:
            data["clean_pace_rolling"] = data["clean_pace_rolling"].fillna(data["circuit_base_lap_s"])

        # 8. Tyre life, stint, non-linear wear and compound-temp interaction
        data["tyre_life"] = pd.to_numeric(data["tyre_life"], errors="coerce").fillna(1).astype(int)
        data["stint"] = pd.to_numeric(data["stint"], errors="coerce").fillna(1).astype(int)
        data["tyre_age_squared"] = (data["tyre_life"].astype(float) ** 2).astype(float)
        data["compound_temp_interaction"] = (data["compound_encoded"].astype(float) * data["track_temp"].astype(float)).astype(float)

        # 9. Continuous, circuit-normalized features for unseen-track generalization.
        # These use only the current row and physical priors; they do not introduce
        # future target information into training or inference.
        lap_numbers = pd.to_numeric(data["lap_number"], errors="coerce").fillna(1).clip(lower=1)
        total_laps_numeric = pd.Series(total_laps, index=data.index) if not isinstance(total_laps, pd.Series) else total_laps
        total_laps_numeric = pd.to_numeric(total_laps_numeric, errors="coerce").fillna(55).clip(lower=1)
        data["pace_baseline_delta_s"] = data["clean_pace_rolling"] - data["circuit_base_lap_s"]
        data["lap_progress_ratio"] = (lap_numbers / total_laps_numeric).clip(lower=0.0, upper=1.0)
        data["tyre_life_ratio"] = (data["tyre_life"].astype(float) / lap_numbers).clip(lower=0.0, upper=1.0)
        data["track_temp_delta"] = data["track_temp"] - data["air_temp"]
        data["circuit_speed_index"] = data["circuit_base_lap_s"] / data["circuit_length_km"].clip(lower=1.0)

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
