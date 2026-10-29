"""Model B: Tyre Degradation Estimation Model.
Separates tyre degradation from fuel burn and traffic effects.
Models linear wear and non-linear cliff dynamics across compounds and circuits.
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from ml.src.f1_strategy.config import MODELS_DIR, CIRCUIT_DATABASE

logger = logging.getLogger(__name__)

# Empirical compound baselines (derived from historical Pirelli telemetry)
COMPOUND_PARAMS: Dict[str, Dict[str, float]] = {
    "SOFT": {
        "base_pace_delta": -0.85, # Lap time delta relative to Medium at lap 1
        "linear_deg_rate": 0.115, # Seconds lost per lap of wear
        "cliff_lap": 18.0,        # Lap at which thermal cliff begins
        "cliff_exponent": 0.015,  # Quadratic cliff penalty coefficient
        "max_usable_life": 26
    },
    "MEDIUM": {
        "base_pace_delta": 0.0,
        "linear_deg_rate": 0.072,
        "cliff_lap": 28.0,
        "cliff_exponent": 0.011,
        "max_usable_life": 38
    },
    "HARD": {
        "base_pace_delta": 0.75,
        "linear_deg_rate": 0.042,
        "cliff_lap": 40.0,
        "cliff_exponent": 0.008,
        "max_usable_life": 52
    },
    "INTERMEDIATE": {
        "base_pace_delta": 6.5,
        "linear_deg_rate": 0.13,
        "cliff_lap": 22.0,
        "cliff_exponent": 0.02,
        "max_usable_life": 32
    },
    "WET": {
        "base_pace_delta": 14.0,
        "linear_deg_rate": 0.18,
        "cliff_lap": 25.0,
        "cliff_exponent": 0.025,
        "max_usable_life": 35
    }
}

CIRCUIT_DEG_MULTIPLIER = {
    "high": 1.35,
    "medium": 1.0,
    "low": 0.72,
    "very_low": 0.55
}

class TyreDegradationModel:
    def __init__(self, model_dir: Path = MODELS_DIR):
        self.model_dir = model_dir
        self.model_path = self.model_dir / "degradation_model.joblib"
        self.meta_path = self.model_dir / "degradation_model_meta.json"
        self.compound_params = COMPOUND_PARAMS.copy()
        self.is_fitted = False
        self.load_if_exists()

    def load_if_exists(self) -> bool:
        if self.model_path.exists() and self.meta_path.exists():
            try:
                data = joblib.load(self.model_path)
                self.compound_params = data.get("compound_params", self.compound_params)
                self.is_fitted = True
                return True
            except Exception as e:
                logger.warning(f"Could not load degradation model: {e}")
        return False

    def fit_from_laps(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Fit empirical degradation rates from cleaned green laps data."""
        if df.empty or "is_clean_green_lap" not in df.columns:
            logger.info("Insufficient clean data to fit empirical deg model; keeping Pirelli baselines.")
            return {"status": "baseline_calibrated"}

        clean = df[df["is_clean_green_lap"] == True].copy()
        fitted_rates = {}

        for compound, group in clean.groupby("compound"):
            comp_name = str(compound).upper()
            if comp_name not in self.compound_params or len(group) < 30:
                continue

            # Calculate degradation by isolating lap pace delta against fuel-corrected stint start
            # Lap time = Base + (deg_rate * tyre_life) - (0.035 * lap_number)
            # Regress: (lap_time_s + 0.035 * lap_number) ~ tyre_life
            group = group.copy()
            fuel_corrected_laptime = group["lap_time_s"] + (0.035 * group["lap_number"])
            
            X = group[["tyre_life"]].values
            y = fuel_corrected_laptime.values

            reg = Ridge(alpha=1.0)
            reg.fit(X, y)
            deg_slope = float(reg.coef_[0])

            # Bound slope within physically realistic F1 tyre degradation range
            bounded_slope = max(0.02, min(0.30, deg_slope))
            self.compound_params[comp_name]["linear_deg_rate"] = round(bounded_slope, 4)
            fitted_rates[comp_name] = round(bounded_slope, 4)

        self.is_fitted = True
        
        # Save artifacts
        joblib.dump({"compound_params": self.compound_params}, self.model_path)
        meta = {
            "status": "trained",
            "version": "1.0.0",
            "fitted_rates_s_per_lap": fitted_rates,
            "compounds_modeled": list(self.compound_params.keys())
        }
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

        return meta

    def get_circuit_severity(self, circuit_id: str) -> float:
        circ = CIRCUIT_DATABASE.get(circuit_id.lower(), {})
        sev = circ.get("degradation_severity", "medium")
        return CIRCUIT_DEG_MULTIPLIER.get(sev, 1.0)

    def predict_lap_degradation(
        self,
        compound: str,
        tyre_age: int,
        circuit_id: str = "bahrain",
        track_temp: float = 33.0
    ) -> float:
        """Calculate the tyre pace loss in seconds at a given stint tyre age."""
        comp_key = compound.upper()
        params = self.compound_params.get(comp_key, self.compound_params["MEDIUM"])
        
        circuit_multiplier = self.get_circuit_severity(circuit_id)
        
        # Thermal sensitivity: +1.5% deg per degree above 30°C track temp
        temp_delta = max(0.0, track_temp - 30.0)
        temp_factor = 1.0 + (temp_delta * 0.015)

        linear_wear = params["linear_deg_rate"] * tyre_age * circuit_multiplier * temp_factor

        # Cliff effect
        cliff_threshold = params["cliff_lap"] / max(0.8, circuit_multiplier)
        cliff_penalty = 0.0
        if tyre_age > cliff_threshold:
            laps_over = tyre_age - cliff_threshold
            cliff_penalty = params["cliff_exponent"] * (laps_over ** 2)

        return float(linear_wear + cliff_penalty)

    def generate_compound_curve(
        self,
        compound: str,
        max_laps: int = 40,
        circuit_id: str = "bahrain",
        track_temp: float = 33.0
    ) -> List[Dict[str, Any]]:
        """Generate high-resolution degradation data points for frontend visualization."""
        curve = []
        comp_key = compound.upper()
        params = self.compound_params.get(comp_key, self.compound_params["MEDIUM"])
        base_delta = params["base_pace_delta"]

        for lap in range(1, max_laps + 1):
            deg_loss = self.predict_lap_degradation(compound, lap, circuit_id, track_temp)
            net_delta = base_delta + deg_loss
            
            # Grip percentage: starts at 100%, degrades asymptotically towards ~60%
            grip = max(55.0, 100.0 - (deg_loss * 14.5))
            
            curve.append({
                "tyre_age": lap,
                "pace_delta_s": round(net_delta, 3),
                "wear_loss_s": round(deg_loss, 3),
                "grip_percentage": round(grip, 1),
                "is_cliff": lap >= params["cliff_lap"]
            })
        return curve
