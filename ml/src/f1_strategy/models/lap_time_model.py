"""Model A: Lap-Time Prediction Model.
Predicts green-flag race lap times considering circuit, driver, compound, tyre age,
fuel effect, and track conditions.
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score

from ml.src.f1_strategy.config import MODELS_DIR, CIRCUIT_DATABASE
from ml.src.f1_strategy.features.builder import FeatureBuilder, FEATURE_COLUMNS, TARGET_COLUMN

logger = logging.getLogger(__name__)

class LapTimeModel:
    def __init__(self, model_dir: Path = MODELS_DIR):
        self.model_dir = model_dir
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.model_path = self.model_dir / "lap_time_model.joblib"
        self.metadata_path = self.model_dir / "lap_time_model_meta.json"
        self.feature_builder = FeatureBuilder()
        self.model = None
        self.metadata: Dict[str, Any] = {}
        self.load_if_exists()

    def load_if_exists(self) -> bool:
        if self.model_path.exists() and self.metadata_path.exists():
            try:
                self.model = joblib.load(self.model_path)
                with open(self.metadata_path, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
                return True
            except Exception as e:
                logger.warning(f"Could not load existing lap time model: {e}")
        return False

    def train(
        self,
        df: pd.DataFrame,
        test_season: int = 2024
    ) -> Dict[str, Any]:
        """Train lap time predictor using chronological season-aware validation."""
        self.feature_builder.fit_mappings(df)

        # Chronological train-test split by season to prevent future leakage
        if "season" in df.columns and len(df["season"].unique()) > 1:
            train_df = df[df["season"] < test_season].copy()
            test_df = df[df["season"] >= test_season].copy()
            if test_df.empty: # Fallback if test season not yet in data
                train_df = df.iloc[:int(len(df) * 0.8)].copy()
                test_df = df.iloc[int(len(df) * 0.8):].copy()
        else:
            # Deterministic chronological split
            split_idx = int(len(df) * 0.8)
            train_df = df.iloc[:split_idx].copy()
            test_df = df.iloc[split_idx:].copy()

        X_train, y_train = self.feature_builder.prepare_dataset(train_df, filter_clean_laps=True)
        X_test, y_test = self.feature_builder.prepare_dataset(test_df, filter_clean_laps=True)

        if len(X_train) == 0:
            raise ValueError("Training dataset is empty after filtering clean laps.")

        # Try LightGBM Regressor, fallback to GradientBoostingRegressor
        model_type = "lightgbm"
        try:
            import lightgbm as lgb
            self.model = lgb.LGBMRegressor(
                n_estimators=150,
                learning_rate=0.05,
                max_depth=6,
                num_leaves=31,
                min_child_samples=20,
                random_state=42,
                verbosity=-1
            )
            self.model.fit(X_train, y_train)
        except Exception as e:
            logger.warning(f"LightGBM failed ({e}), falling back to sklearn GradientBoostingRegressor.")
            from sklearn.ensemble import GradientBoostingRegressor
            model_type = "sklearn_gradient_boosting"
            self.model = GradientBoostingRegressor(
                n_estimators=100,
                learning_rate=0.08,
                max_depth=4,
                random_state=42
            )
            self.model.fit(X_train, y_train)

        # Evaluation metrics
        train_preds = self.model.predict(X_train)
        test_preds = self.model.predict(X_test) if len(X_test) > 0 else train_preds
        y_eval = y_test if len(X_test) > 0 else y_train

        mae = float(mean_absolute_error(y_eval, test_preds))
        rmse = float(root_mean_squared_error(y_eval, test_preds))
        r2 = float(r2_score(y_eval, test_preds))

        # Save artifacts
        joblib.dump(self.model, self.model_path)

        self.metadata = {
            "model_type": model_type,
            "version": "1.0.0",
            "features": FEATURE_COLUMNS,
            "target": TARGET_COLUMN,
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
            "r2": round(r2, 4),
            "status": "ready"
        }

        with open(self.metadata_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, indent=2)

        logger.info(f"Lap time model trained. MAE: {mae:.3f}s, RMSE: {rmse:.3f}s, R²: {r2:.3f}")
        return self.metadata

    def predict_lap(
        self,
        circuit_id: str,
        driver: str,
        team: str,
        compound: str,
        lap_number: int,
        tyre_life: int,
        stint: int = 1,
        air_temp: float = 25.0,
        track_temp: float = 33.0,
        rainfall: int = 0,
        season: int = 2024,
        reg_era: Optional[str] = None
    ) -> float:
        """Inference for a single lap under given race conditions."""
        # Baseline circuit lookup if model is not loaded or for sanity check
        circuit_info = CIRCUIT_DATABASE.get(circuit_id.lower(), {})
        base_lap = circuit_info.get("base_laptime", 90.0)

        if self.model is None:
            # Fallback empirical physics model if ML model not yet trained
            compound_delta = {"SOFT": -0.8, "MEDIUM": 0.0, "HARD": 0.7, "INTERMEDIATE": 5.0, "WET": 12.0}.get(compound.upper(), 0.0)
            deg_rate = {"SOFT": 0.11, "MEDIUM": 0.075, "HARD": 0.045}.get(compound.upper(), 0.08)
            fuel_benefit = -0.035 * lap_number
            rain_penalty = 14.0 if rainfall else 0.0
            return base_lap + compound_delta + (tyre_life * deg_rate) + fuel_benefit + rain_penalty

        resolved_era = reg_era or ("active_aero_2026" if season >= 2026 else ("ground_effect_18in" if season >= 2022 else "turbo_hybrid_13in"))

        # Prepare feature row
        circuit_name = circuit_info.get("name", circuit_id)
        df_row = pd.DataFrame([{
            "circuit": circuit_name,
            "event_name": circuit_name,
            "driver": driver.upper(),
            "team": team,
            "compound": compound.upper(),
            "lap_number": lap_number,
            "tyre_life": tyre_life,
            "stint": stint,
            "clean_pace_rolling": base_lap,
            "air_temp": air_temp,
            "track_temp": track_temp,
            "rainfall": rainfall,
            "season": season,
            "reg_era": resolved_era,
            "lap_time_s": base_lap
        }])

        X = self.feature_builder.transform(df_row)[FEATURE_COLUMNS]
        pred = float(self.model.predict(X)[0])
        return pred
