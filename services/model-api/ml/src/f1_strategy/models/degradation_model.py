"""Model B: Tyre Degradation Estimation Model.
Separates tyre degradation from fuel burn and traffic effects.
Models linear wear and non-linear cliff dynamics across compounds and circuits.
Uses Empirical Bayes / Hierarchical Shrinkage to combine Pirelli physical priors
with empirical observations from authentic historical stints.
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

# Domain/Physical compound priors (derived from Pirelli F1 technical specifications)
COMPOUND_PRIORS: Dict[str, Dict[str, float]] = {
    "SOFT": {
        "base_pace_delta": -0.85,
        "prior_deg_rate": 0.115,
        "prior_sigma": 0.035,
        "cliff_lap": 18.0,
        "cliff_exponent": 0.015,
        "max_usable_life": 26
    },
    "MEDIUM": {
        "base_pace_delta": 0.0,
        "prior_deg_rate": 0.072,
        "prior_sigma": 0.025,
        "cliff_lap": 28.0,
        "cliff_exponent": 0.011,
        "max_usable_life": 38
    },
    "HARD": {
        "base_pace_delta": 0.75,
        "prior_deg_rate": 0.042,
        "prior_sigma": 0.020,
        "cliff_lap": 40.0,
        "cliff_exponent": 0.008,
        "max_usable_life": 52
    },
    "INTERMEDIATE": {
        "base_pace_delta": 6.5,
        "prior_deg_rate": 0.130,
        "prior_sigma": 0.045,
        "cliff_lap": 22.0,
        "cliff_exponent": 0.020,
        "max_usable_life": 32
    },
    "WET": {
        "base_pace_delta": 14.0,
        "prior_deg_rate": 0.180,
        "prior_sigma": 0.055,
        "cliff_lap": 25.0,
        "cliff_exponent": 0.025,
        "max_usable_life": 35
    }
}

# Alias for backwards compatibility
COMPOUND_PARAMS = COMPOUND_PRIORS


CIRCUIT_DEG_PRIOR_MULTIPLIER = {
    "high": 1.35,
    "medium": 1.00,
    "low": 0.72,
    "very_low": 0.55
}


class TyreDegradationModel:
    def __init__(self, model_dir: Path = MODELS_DIR):
        self.model_dir = model_dir
        self.model_path = self.model_dir / "degradation_model.joblib"
        self.meta_path = self.model_dir / "degradation_model_meta.json"
        
        # Initialize compound params from priors
        self.compound_params: Dict[str, Dict[str, Any]] = {}
        for comp, pri in COMPOUND_PRIORS.items():
            self.compound_params[comp] = {
                "base_pace_delta": pri["base_pace_delta"],
                "linear_deg_rate": pri["prior_deg_rate"],
                "cliff_lap": pri["cliff_lap"],
                "cliff_exponent": pri["cliff_exponent"],
                "max_usable_life": pri["max_usable_life"],
                "uncertainty_sigma": pri["prior_sigma"]
            }
            
        self.circuit_multipliers: Dict[str, float] = {}
        self.driver_factors: Dict[str, float] = {}
        self.is_fitted = False
        self.load_if_exists()

    def load_if_exists(self) -> bool:
        if self.model_path.exists() and self.meta_path.exists():
            try:
                data = joblib.load(self.model_path)
                self.compound_params = data.get("compound_params", self.compound_params)
                self.circuit_multipliers = data.get("circuit_multipliers", self.circuit_multipliers)
                self.driver_factors = data.get("driver_factors", self.driver_factors)
                self.is_fitted = True
                return True
            except Exception as e:
                logger.warning(f"Could not load degradation model: {e}")
        return False

    def fit_from_laps(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Fit empirical degradation rates using hierarchical Empirical Bayes shrinkage.
        Separates physical priors from observed stint telemetry, estimating:
        1. Compound wear rates and standard errors.
        2. Empirical circuit degradation severity multipliers.
        3. Driver tyre preservation factors.
        4. Non-linear cliff onset laps.
        """
        if df.empty or "is_clean_green_lap" not in df.columns:
            logger.info("Insufficient clean data to fit empirical deg model; keeping Pirelli priors.")
            return {"status": "prior_calibrated"}

        clean = df[df["is_clean_green_lap"] == True].copy()
        
        stint_keys = [c for c in ["season", "round", "driver", "stint"] if c in clean.columns]
        if len(stint_keys) < 2:
            stint_keys = ["driver", "stint"]

        # Step 1: Extract valid stints and calculate empirical wear slope per stint
        stint_records = []
        for (stint_tuple), grp in clean.groupby(stint_keys):
            if len(grp) < 5:
                continue
            comp = str(grp["compound"].iloc[0]).upper()
            if comp not in COMPOUND_PRIORS:
                continue

            # Fuel-corrected lap time: standard F1 burn effect ~0.033 s per lap
            p0 = grp.head(3)["lap_time_s"].median()
            corrected_lap_delta = grp["lap_time_s"] - p0 + 0.033 * (grp["tyre_life"] - 1)
            
            valid_mask = (
                (grp["tyre_life"] >= 1) & 
                (grp["tyre_life"] <= 55) & 
                (corrected_lap_delta >= -2.0) & 
                (corrected_lap_delta <= 5.0)
            )
            
            if valid_mask.sum() >= 5:
                x = grp.loc[valid_mask, "tyre_life"].values
                y = corrected_lap_delta.loc[valid_mask].values
                # Linear slope
                slope, intercept = np.polyfit(x, y, 1)
                
                driver = grp["driver"].iloc[0] if "driver" in grp.columns else "UNKNOWN"
                event = grp["event_name"].iloc[0] if "event_name" in grp.columns else "UNKNOWN"
                circuit_key = str(grp["circuit_id"].iloc[0]).lower() if "circuit_id" in grp.columns else "generic"

                stint_records.append({
                    "compound": comp,
                    "slope": float(slope),
                    "driver": str(driver),
                    "event": str(event),
                    "circuit_key": circuit_key,
                    "n_laps": int(len(x))
                })

        stint_df = pd.DataFrame(stint_records)
        total_fitted_stints = len(stint_df)
        logger.info(f"Extracted {total_fitted_stints} authentic valid stints for degradation fitting.")

        # Step 2: Hierarchical Empirical Bayes compound estimation
        empirical_meta = {}
        posterior_meta = {}

        for comp, pri in COMPOUND_PRIORS.items():
            prior_mu = pri["prior_deg_rate"]
            prior_sigma = pri["prior_sigma"]
            prior_var = prior_sigma ** 2

            comp_stints = stint_df[stint_df["compound"] == comp] if not stint_df.empty else pd.DataFrame()
            n_stints = len(comp_stints)

            if n_stints >= 10:
                obs_mu = float(comp_stints["slope"].mean())
                obs_std = float(comp_stints["slope"].std()) if n_stints > 1 else prior_sigma
                obs_var = max(0.001 ** 2, (obs_std ** 2) / n_stints)

                # Empirical Bayes posterior mean:
                # mu_post = (prior_mu / prior_var + obs_mu / obs_var) / (1 / prior_var + 1 / obs_var)
                prec_prior = 1.0 / prior_var
                prec_obs = 1.0 / obs_var
                post_mu = (prior_mu * prec_prior + obs_mu * prec_obs) / (prec_prior + prec_obs)
                post_sigma = float(np.sqrt(1.0 / (prec_prior + prec_obs)))

                # Enforce physical sanity bounds
                bounds = {
                    "SOFT": (0.070, 0.150),
                    "MEDIUM": (0.045, 0.095),
                    "HARD": (0.028, 0.060),
                    "INTERMEDIATE": (0.080, 0.180),
                    "WET": (0.100, 0.220)
                }
                low_b, high_b = bounds.get(comp, (0.02, 0.20))
                bounded_post_mu = float(np.clip(post_mu, low_b, high_b))

                empirical_meta[comp] = {
                    "sample_stints": n_stints,
                    "measured_mean_slope": round(obs_mu, 4),
                    "measured_std": round(obs_std, 4),
                    "standard_error": round(float(np.sqrt(obs_var)), 4)
                }
                posterior_meta[comp] = {
                    "posterior_deg_rate": round(bounded_post_mu, 4),
                    "uncertainty_sigma": round(post_sigma, 4),
                    "prior_weight_pct": round((prec_prior / (prec_prior + prec_obs)) * 100.0, 1)
                }

                self.compound_params[comp]["linear_deg_rate"] = round(bounded_post_mu, 4)
                self.compound_params[comp]["uncertainty_sigma"] = round(max(0.04, post_sigma), 4)
            else:
                # Keep prior when data is sparse (e.g. wet stints)
                empirical_meta[comp] = {
                    "sample_stints": n_stints,
                    "measured_mean_slope": round(float(comp_stints["slope"].mean()), 4) if n_stints > 0 else None,
                    "note": "Sparse sample, defaulting to Pirelli technical prior"
                }
                posterior_meta[comp] = {
                    "posterior_deg_rate": prior_mu,
                    "uncertainty_sigma": prior_sigma,
                    "prior_weight_pct": 100.0
                }
                self.compound_params[comp]["linear_deg_rate"] = prior_mu
                self.compound_params[comp]["uncertainty_sigma"] = prior_sigma

        # Step 3: Circuit Degradation Severity Multipliers
        # Estimate empirical circuit severity relative to global dry average wear
        dry_stints = stint_df[stint_df["compound"].isin(["SOFT", "MEDIUM", "HARD"])]
        global_dry_mean = float(dry_stints["slope"].mean()) if len(dry_stints) > 20 else 0.045
        
        circuit_empirical = {}
        if not dry_stints.empty:
            for circ_id, cinfo in CIRCUIT_DATABASE.items():
                circ_name = cinfo.get("name", "").lower()
                prior_sev = cinfo.get("degradation_severity", "medium")
                prior_mult = CIRCUIT_DEG_PRIOR_MULTIPLIER.get(prior_sev, 1.0)

                # Match stints by event name or circuit_key
                matched_stints = dry_stints[
                    dry_stints["circuit_key"].str.contains(circ_id, case=False, na=False) |
                    dry_stints["event"].str.lower().str.contains(circ_id, case=False, na=False) |
                    dry_stints["event"].str.lower().str.contains(circ_name.split()[0], case=False, na=False)
                ]
                
                n_circ_stints = len(matched_stints)
                if n_circ_stints >= 10:
                    raw_ratio = float(matched_stints["slope"].mean() / max(0.01, global_dry_mean))
                    # Empirical Bayes shrinkage towards category prior: shrinkage parameter kappa = 20
                    kappa = 20.0
                    weight = n_circ_stints / (n_circ_stints + kappa)
                    blended_mult = weight * raw_ratio + (1.0 - weight) * prior_mult
                    # Clip between 0.50 and 1.60
                    final_mult = float(np.clip(blended_mult, 0.50, 1.60))
                    self.circuit_multipliers[circ_id] = round(final_mult, 3)
                    circuit_empirical[circ_id] = {
                        "stints": n_circ_stints,
                        "raw_ratio": round(raw_ratio, 3),
                        "prior_category": prior_sev,
                        "prior_multiplier": prior_mult,
                        "empirical_multiplier": round(final_mult, 3)
                    }
                else:
                    self.circuit_multipliers[circ_id] = prior_mult
                    circuit_empirical[circ_id] = {
                        "stints": n_circ_stints,
                        "prior_category": prior_sev,
                        "prior_multiplier": prior_mult,
                        "empirical_multiplier": prior_mult,
                        "note": "Calibrated from category prior due to sample size"
                    }

        # Step 4: Driver Tyre Preservation Factors
        driver_factors = {}
        if not dry_stints.empty:
            for driver_code, d_stints in dry_stints.groupby("driver"):
                if len(d_stints) >= 15:
                    # Deviation from compound average
                    comp_means = dry_stints.groupby("compound")["slope"].mean()
                    expected_slopes = d_stints["compound"].map(comp_means)
                    delta_wear = float((d_stints["slope"] - expected_slopes).mean())
                    # Scaling: 1.0 is neutral, 0.94 is 6% superior tyre preservation
                    preservation_factor = float(np.clip(1.0 + (delta_wear / max(0.01, global_dry_mean)), 0.90, 1.12))
                    driver_factors[driver_code] = round(preservation_factor, 3)
        self.driver_factors = driver_factors

        self.is_fitted = True

        # Save model and comprehensive metadata
        joblib.dump({
            "compound_params": self.compound_params,
            "circuit_multipliers": self.circuit_multipliers,
            "driver_factors": self.driver_factors
        }, self.model_path)

        meta = {
            "status": "trained",
            "version": "2.0.0",
            "fitting_method": "Empirical Bayes Hierarchical Shrinkage",
            "total_authentic_stints": total_fitted_stints,
            "priors": {
                comp: {
                    "prior_deg_rate": p["prior_deg_rate"],
                    "prior_sigma": p["prior_sigma"],
                    "cliff_lap": p["cliff_lap"]
                }
                for comp, p in COMPOUND_PRIORS.items()
            },
            "empirical_measurements": empirical_meta,
            "posterior_parameters": posterior_meta,
            "circuit_severity_calibration": circuit_empirical,
            "driver_preservation_factors": driver_factors,
            "compounds_modeled": list(self.compound_params.keys())
        }

        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

        logger.info("TyreDegradationModel fitted and persisted successfully.")
        return meta

    def get_circuit_severity(self, circuit_id: str) -> float:
        circ_key = circuit_id.lower()
        if circ_key in self.circuit_multipliers:
            return self.circuit_multipliers[circ_key]
        circ = CIRCUIT_DATABASE.get(circ_key, {})
        sev = circ.get("degradation_severity", "medium")
        return CIRCUIT_DEG_PRIOR_MULTIPLIER.get(sev, 1.0)

    def predict_lap_degradation(
        self,
        compound: str,
        tyre_age: int,
        circuit_id: str = "bahrain",
        track_temp: float = 33.0,
        driver: Optional[str] = None
    ) -> float:
        """Calculate the tyre pace loss in seconds at a given stint tyre age."""
        comp_key = compound.upper()
        params = self.compound_params.get(comp_key, self.compound_params["MEDIUM"])
        
        circuit_multiplier = self.get_circuit_severity(circuit_id)
        
        # Driver tyre management effect
        driver_factor = self.driver_factors.get(driver, 1.0) if driver else 1.0

        # Thermal sensitivity: +1.5% deg per degree above 30°C track temp
        temp_delta = max(0.0, track_temp - 30.0)
        temp_factor = 1.0 + (temp_delta * 0.015)

        linear_wear = (
            params["linear_deg_rate"] * 
            tyre_age * 
            circuit_multiplier * 
            temp_factor * 
            driver_factor
        )

        # Cliff effect: onset accelerated on high degradation tracks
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
        track_temp: float = 33.0,
        driver: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Generate high-resolution degradation data points for frontend visualization."""
        curve = []
        comp_key = compound.upper()
        params = self.compound_params.get(comp_key, self.compound_params["MEDIUM"])
        base_delta = params["base_pace_delta"]

        sigma_base = params.get("uncertainty_sigma", 0.05)

        for lap in range(1, max_laps + 1):
            deg_loss = self.predict_lap_degradation(compound, lap, circuit_id, track_temp, driver=driver)
            net_delta = base_delta + deg_loss
            # Uncertainty scales with sqrt(lap / 4) to reflect increasing variance with stint age
            sigma = sigma_base * np.sqrt(max(1.0, lap / 4.0))
            
            # Grip percentage: starts at 100%, degrades asymptotically towards ~55%
            grip = max(55.0, 100.0 - (deg_loss * 14.5))
            
            curve.append({
                "tyre_age": lap,
                "pace_delta_s": round(net_delta, 3),
                "pace_delta_lower_s": round(net_delta - 1.96 * sigma, 3),
                "pace_delta_upper_s": round(net_delta + 1.96 * sigma, 3),
                "wear_loss_s": round(deg_loss, 3),
                "grip_percentage": round(grip, 1),
                "uncertainty_sigma_s": round(sigma, 3),
                "is_cliff": lap >= params["cliff_lap"]
            })
        return curve
