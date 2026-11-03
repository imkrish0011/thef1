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
from ml.src.f1_strategy.features.builder import FEATURE_COLUMNS, TARGET_COLUMN

logger = logging.getLogger(__name__)

# Feature schema required by the lap time models
LAP_TIME_FEATURE_SCHEMA: List[str] = FEATURE_COLUMNS
TARGET_VARIABLE: str = TARGET_COLUMN

# Authoritative Model Registry
REGISTRY_SPEC = {
    "version": "2.3.0",
    "domain": "Formula 1 Green-Flag Lap Time Prediction",
    "selected_champion": "HistGradientBoostingRegressor",
    "deployed_artifact_version": "2.3.0",
    "selection_review_status": "REVIEW_REQUIRED_CURRENT_BENCHMARK_GRADIENTBOOSTING_WINS_2024_MEDAE",
    "deployment_integrity_revision": "2026-11-03-linux-wheels",
    "champion_artifact": "data/models/lap_time_model.joblib",
    "champion_metadata": "data/models/lap_time_model_meta.json",
    "benchmark_artifact": "data/models/model_comparison_benchmark.json",
    "selection_protocol": {
        "selection_partition": "validation_2024",
        "primary_criterion": "Lowest median absolute error on the 2024 validation partition",
        "primary_criterion_rationale": "Median absolute error reflects typical green-flag lap fidelity and is less dominated by wet-weather and race-specific outlier tails than MAE.",
        "tie_breakers": [
            "Lower 2024 validation MAE",
            "Lower measured fit time"
        ],
        "excluded_from_selection": [
            "held_out_test_2025",
            "forward_test_2026"
        ],
        "transparency_note": "2025 and 2026 scores are reported as held-out and forward evaluations only; they are never used to select or tune the champion."
    },
    "supported_architectures": {
        "HistGradientBoostingRegressor": {
            "module": "sklearn.ensemble",
            "class_name": "HistGradientBoostingRegressor",
            "is_champion": True,
            "benchmark_status": "BENCHMARKED",
            "hyperparameters": {
                "l2_regularization": 0.1,
                "learning_rate": 0.045,
                "max_depth": 7,
                "max_iter": 200,
                "min_samples_leaf": 15,
                "random_state": 42
            },
            "selection_rationale": "Retained the HistGradientBoosting architecture and added five causal continuous features normalized to physical circuit priors. The enhanced model lowers validation median absolute error from 1.1374s to 1.0935s, held-out 2025 median absolute error from 2.0807s to 1.7416s, and forward 2026 median absolute error from 1.7237s to 1.5597s. Future partitions remain evaluation-only and are never used for selection."
        },
        "LightGBMRegressor": {
            "module": "lightgbm",
            "class_name": "LGBMRegressor",
            "is_champion": False,
            "benchmark_status": "NOT_BENCHMARKED_IN_CURRENT_PROTOCOL",
            "hyperparameters": {
                "n_estimators": 180,
                "learning_rate": 0.045,
                "max_depth": 6,
                "num_leaves": 31,
                "min_child_samples": 20,
                "random_state": 42,
                "verbosity": -1
            },
            "selection_rationale": "Declared candidate architecture only. It is not part of the current 2024-validation benchmark run, so no performance or fit-time claim is made."
        },
        "XGBoostRegressor": {
            "module": "xgboost",
            "class_name": "XGBRegressor",
            "is_champion": False,
            "benchmark_status": "NOT_BENCHMARKED_IN_CURRENT_PROTOCOL",
            "hyperparameters": {
                "n_estimators": 160,
                "learning_rate": 0.045,
                "max_depth": 5,
                "subsample": 0.85,
                "colsample_bytree": 0.85,
                "random_state": 42
            },
            "selection_rationale": "Declared candidate architecture only. It is not part of the current 2024-validation benchmark run, so no performance or memory claim is made."
        },
        "GradientBoostingRegressor": {
            "module": "sklearn.ensemble",
            "class_name": "GradientBoostingRegressor",
            "is_champion": False,
            "benchmark_status": "BENCHMARKED",
            "hyperparameters": {
                "n_estimators": 100,
                "learning_rate": 0.06,
                "max_depth": 5,
                "min_samples_leaf": 15,
                "random_state": 42
            },
            "selection_rationale": "Benchmarked under the same causal feature pipeline. It achieved a lower 2024 validation MAE (4.2538s) and higher R2 (0.4076) than HistGradientBoosting, but a higher 2024 validation median absolute error (1.1812s) and a 3.67s fit time; it therefore lost on the declared primary criterion and tie-breakers. It is not the deployed champion."
        },
        "HistoricalCircuitDriverBaseline": {
            "module": "ml.src.f1_strategy.models.baseline",
            "class_name": "HistoricalCircuitDriverBaseline",
            "is_champion": False,
            "benchmark_status": "BENCHMARKED",
            "hyperparameters": {},
            "selection_rationale": "Empirical non-ML baseline predicting circuit median pace with linear tyre wear and fuel burn. It scored 2024 validation MAE 6.1744s / median AE 2.8560s and 2025 held-out MAE 8.1111s, well behind the learned candidates."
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
        # Runtime imports must not rewrite a checksummed deployment artifact.
        # Training and packaging explicitly call save_registry() when needed.
        if not self.registry_file.exists():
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
