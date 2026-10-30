"""Authoritative Model Registry for F1 Strategy AI.
Defines supported architectures, hyperparameter configurations, feature schemas,
validation results, selected champion model, and model artifact locations.
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import joblib

from ml.src.f1_strategy.config import MODELS_DIR

logger = logging.getLogger(__name__)

# Feature schema required by the lap time models
LAP_TIME_FEATURE_SCHEMA: List[str] = [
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

TARGET_VARIABLE = "lap_time_s"

# Authoritative Model Registry
REGISTRY_SPEC = {
    "version": "2.1.0",
    "domain": "Formula 1 Green-Flag Lap Time Prediction",
    "selected_champion": "HistGradientBoostingRegressor",
    "champion_artifact": "data/models/lap_time_model.joblib",
    "champion_metadata": "data/models/lap_time_model_meta.json",
    "supported_architectures": {
        "HistGradientBoostingRegressor": {
            "module": "sklearn.ensemble",
            "class_name": "HistGradientBoostingRegressor",
            "is_champion": True,
            "hyperparameters": {
                "l2_regularization": 0.1,
                "learning_rate": 0.045,
                "max_depth": 7,
                "max_iter": 200,
                "min_samples_leaf": 15,
                "random_state": 42
            },
            "selection_rationale": "Superior generalization on held-out 2025 races (MAE 4.618s, MedAE 1.134s) and forward 2026 races (MAE 4.805s, MedAE 1.408s) with native histogram binning robustness against wet-to-dry pace transitions."
        },
        "LightGBMRegressor": {
            "module": "lightgbm",
            "class_name": "LGBMRegressor",
            "is_champion": False,
            "hyperparameters": {
                "n_estimators": 180,
                "learning_rate": 0.045,
                "max_depth": 6,
                "num_leaves": 31,
                "min_child_samples": 20,
                "random_state": 42,
                "verbosity": -1
            },
            "selection_rationale": "High training speed (0.58s) but slightly higher held-out MAE (4.953s) than HistGradientBoosting."
        },
        "XGBoostRegressor": {
            "module": "xgboost",
            "class_name": "XGBRegressor",
            "is_champion": False,
            "hyperparameters": {
                "n_estimators": 160,
                "learning_rate": 0.045,
                "max_depth": 5,
                "subsample": 0.85,
                "colsample_bytree": 0.85,
                "random_state": 42
            },
            "selection_rationale": "Strong validation fit (2024 MAE 3.857s) but larger memory footprint and higher test error variance."
        },
        "GradientBoostingRegressor": {
            "module": "sklearn.ensemble",
            "class_name": "GradientBoostingRegressor",
            "is_champion": False,
            "hyperparameters": {
                "n_estimators": 150,
                "learning_rate": 0.06,
                "max_depth": 5,
                "random_state": 42
            },
            "selection_rationale": "Slower training, lower tolerance to extreme outlier laps."
        },
        "HistoricalCircuitDriverBaseline": {
            "module": "ml.src.f1_strategy.models.baseline",
            "class_name": "HistoricalCircuitDriverBaseline",
            "is_champion": False,
            "hyperparameters": {},
            "selection_rationale": "Empirical baseline predicting circuit-driver median pace with linear tyre wear and fuel burn (2025 Test MAE: 8.213s)."
        }
    },
    "feature_schema": LAP_TIME_FEATURE_SCHEMA,
    "target": TARGET_VARIABLE,
    "validation_protocol": {
        "design": "Strict Event-Grouped Chronological Split",
        "partitions": {
            "train": {"seasons": [2021, 2022, 2023], "purpose": "Model fitting and categorical mapping estimation"},
            "validation": {"seasons": [2024], "purpose": "Hyperparameter tuning and model selection"},
            "held_out_test": {"seasons": [2025], "purpose": "Final untouched generalization evaluation"},
            "forward_test": {"seasons": [2026], "purpose": "Forward operational validation on active regulation era"}
        },
        "rules": [
            "Never fit categorical encodings or imputations on validation, test, or forward data.",
            "Never pool validation and test partitions into a single headline metric.",
            "Report median absolute error alongside MAE to properly reflect typical green-flag lap accuracy vs outlier tails.",
            "Never silently replace an empty test partition with training predictions."
        ]
    }
}


class ModelRegistry:
    """Manages model registry specification, verification, and artifact inspection."""
    def __init__(self, model_dir: Path = MODELS_DIR):
        self.model_dir = model_dir
        self.registry_file = self.model_dir / "model_registry.json"
        self.spec = REGISTRY_SPEC
        self.save_registry()

    def save_registry(self) -> None:
        self.model_dir.mkdir(parents=True, exist_ok=True)
        with open(self.registry_file, "w", encoding="utf-8") as f:
            json.dump(self.spec, f, indent=2)

    def export_registry(self) -> Dict[str, Any]:
        return dict(self.spec)

    def update_validation_results(self, validation_results: Dict[str, Any]) -> None:
        self.spec["validation_results"] = validation_results
        self.save_registry()

    def get_champion_name(self) -> str:
        return self.spec["selected_champion"]

    def get_champion_config(self) -> Dict[str, Any]:
        champ = self.get_champion_name()
        return self.spec["supported_architectures"][champ]

    def verify_champion_artifact(self) -> Dict[str, Any]:
        """Inspects the actual loaded joblib file to confirm it matches the registry champion."""
        artifact_path = self.model_dir / "lap_time_model.joblib"
        if not artifact_path.exists():
            return {
                "verified": False,
                "error": f"Artifact does not exist at {artifact_path}"
            }

        try:
            model_obj = joblib.load(artifact_path)
            actual_class = model_obj.__class__.__name__
            expected_class = self.get_champion_name()

            matches = (actual_class == expected_class)
            return {
                "verified": matches,
                "actual_class": actual_class,
                "expected_class": expected_class,
                "artifact_path": str(artifact_path),
                "model_params": {
                    k: getattr(model_obj, k)
                    for k in ["learning_rate", "max_depth", "max_iter", "min_samples_leaf", "l2_regularization"]
                    if hasattr(model_obj, k)
                }
            }
        except Exception as e:
            return {
                "verified": False,
                "error": str(e)
            }


# Singleton registry instance
default_registry = ModelRegistry()
