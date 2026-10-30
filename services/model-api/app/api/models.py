"""Model Status, Inference, and Degradation Curve Endpoints."""
import os
import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
import requests
from fastapi import APIRouter, HTTPException, Query, Header

from ml.src.f1_strategy.config import MODELS_DIR, CIRCUIT_DATABASE
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel
from app.schemas.strategy import LapPredictionRequest, LapPredictionResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Models & ML"])

QUICKML_URL = os.getenv(
    "QUICKML_PREDICT_URL",
    "https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict"
)
# Strictly read from environment variable - no hardcoded credential fallback
QUICKML_KEY = os.getenv("QUICKML_ENDPOINT_KEY", "").strip()
CATALYST_ORG = os.getenv("CATALYST_ORG_ID", "60090914147")
CATALYST_ENV = os.getenv("CATALYST_ENVIRONMENT", "Development")

lap_model = LapTimeModel()
deg_model = TyreDegradationModel()
pit_model = PitLossModel()

@router.get("/models/status")
def get_models_status():
    """Retrieve operational status, versioning, and validation metrics for all 4 models.
    Strictly verifies artifact presence, model fitting, and feature mapping validity.
    """
    lap_artifact = MODELS_DIR / "lap_time_model.joblib"
    lap_meta_file = MODELS_DIR / "lap_time_model_meta.json"
    deg_artifact = MODELS_DIR / "degradation_model.joblib"
    deg_meta_file = MODELS_DIR / "degradation_model_meta.json"
    pit_meta_file = MODELS_DIR / "pit_loss_model_meta.json"

    lap_meta = {}
    if lap_meta_file.exists():
        try:
            with open(lap_meta_file, "r", encoding="utf-8") as f:
                lap_meta = json.load(f)
        except Exception as e:
            logger.warning(f"Failed to read lap_meta: {e}")

    deg_meta = {}
    if deg_meta_file.exists():
        try:
            with open(deg_meta_file, "r", encoding="utf-8") as f:
                deg_meta = json.load(f)
        except Exception as e:
            logger.warning(f"Failed to read deg_meta: {e}")

    pit_meta = {}
    if pit_meta_file.exists():
        try:
            with open(pit_meta_file, "r", encoding="utf-8") as f:
                pit_meta = json.load(f)
        except Exception as e:
            logger.warning(f"Failed to read pit_meta: {e}")

    # Operational readiness verification
    mappings_valid = bool(lap_model.feature_builder and lap_model.feature_builder.is_valid)
    lap_ready = bool(lap_artifact.exists() and lap_model.is_fitted and mappings_valid)
    deg_ready = bool(deg_artifact.exists() and len(deg_model.compound_params) > 0)
    pit_ready = bool(pit_meta_file.exists() and len(pit_model.empirical_circuit_loss) > 0)
    all_ready = bool(lap_ready and deg_ready and pit_ready)

    val_metrics = lap_meta.get("validation_2024_metrics", {})
    test_metrics = lap_meta.get("held_out_test_2025_metrics", {})

    return {
        "models": [
            {
                "id": "model_a_lap_time",
                "name": "Model A: Green-Flag Lap Time Predictor",
                "type": lap_meta.get("model_type", "HistGradientBoostingRegressor"),
                "status": "ready" if lap_ready else "unavailable",
                "version": lap_meta.get("version", "2.2.0"),
                "metrics": {
                    "mae_s": val_metrics.get("mae_s"),
                    "median_ae_s": val_metrics.get("median_ae_s"),
                    "rmse_s": val_metrics.get("rmse_s"),
                    "r2": val_metrics.get("r2_score"),
                    "held_out_2025_mae_s": test_metrics.get("mae_s"),
                    "held_out_2025_median_ae_s": test_metrics.get("median_ae_s")
                } if (val_metrics or test_metrics) else None
            },
            {
                "id": "model_b_degradation",
                "name": "Model B: Compound Wear & Thermal Cliff Estimator",
                "type": "Empirical Bayes Hierarchical Shrinkage",
                "status": "ready" if deg_ready else "unavailable",
                "version": deg_meta.get("version", "2.0.0"),
                "metrics": {
                    "compounds_supported": ["SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"],
                    "authentic_stints_analyzed": deg_meta.get("total_authentic_stints", 1723),
                    "thermal_sensitivity": "+1.5% / °C above 30°C"
                }
            },
            {
                "id": "model_c_pit_loss",
                "name": "Model C: Pit Lane Transit & Service Loss Estimator",
                "type": "Empirical Geometry & Stationary Distribution",
                "status": "ready" if pit_ready else "unavailable",
                "version": pit_meta.get("version", "2.0.0"),
                "metrics": {
                    "circuits_calibrated": len(CIRCUIT_DATABASE),
                    "benchmark_stationary_s": pit_model.benchmark_stationary
                }
            },
            {
                "id": "model_d_strategy_engine",
                "name": "Model D: Multi-Stop Strategy Optimization Engine",
                "type": "Constrained Combinatorial Race Simulator",
                "status": "ready" if all_ready else "degraded_physics_fallback",
                "version": "2.2.0",
                "metrics": {
                    "regulations_enforced": "FIA Minimum 2 Dry Slick Compounds",
                    "sc_vsc_advantage_modeled": True,
                    "fine_grained_search": True
                }
            }
        ],
        "all_ready": all_ready,
        "artifact_verification": {
            "lap_time_model_joblib": lap_artifact.exists(),
            "degradation_model_joblib": deg_artifact.exists(),
            "pit_loss_model_meta": pit_meta_file.exists(),
            "categorical_mappings_valid": mappings_valid
        }
    }

@router.get("/models/degradation-curve")
def get_degradation_curve(
    compound: str = Query("MEDIUM"),
    circuit_id: str = Query("bahrain"),
    track_temp: float = Query(33.0),
    max_laps: int = Query(35)
):
    """Retrieve fine-grained tyre wear and grip degradation data points."""
    curve = deg_model.generate_compound_curve(
        compound=compound,
        max_laps=max_laps,
        circuit_id=circuit_id,
        track_temp=track_temp
    )
    return {
        "compound": compound.upper(),
        "circuit_id": circuit_id,
        "track_temp": track_temp,
        "data_points": curve
    }

@router.post("/predict/lap", response_model=LapPredictionResponse)
def predict_lap(req: LapPredictionRequest):
    """Predict lap time for a given vehicle state."""
    pred_res = lap_model.predict_lap(
        circuit_id=req.circuit_id,
        driver=req.driver,
        team=req.team,
        compound=req.compound,
        lap_number=req.lap_number,
        tyre_life=req.tyre_life,
        stint=req.stint,
        total_laps=req.total_laps,
        air_temp=req.air_temp,
        track_temp=req.track_temp,
        rainfall=req.rainfall,
        season=req.season,
        reg_era=req.reg_era,
        clean_pace_rolling=req.clean_pace_rolling
    )

    pred_s = float(pred_res["predicted_lap_time_s"])
    mins = int(pred_s // 60)
    secs = pred_s % 60
    formatted = f"{mins}:{secs:06.3f}"

    return LapPredictionResponse(
        predicted_lap_time_s=round(pred_s, 3),
        formatted_lap_time=formatted,
        circuit_id=pred_res["circuit_id"],
        driver=pred_res["driver"],
        team=pred_res["team"],
        compound=pred_res["compound"],
        lap_number=pred_res["lap_number"],
        tyre_life=pred_res["tyre_life"],
        total_laps=pred_res["total_laps"],
        season=pred_res["season"],
        reg_era=pred_res["reg_era"],
        is_ml_prediction=pred_res["is_ml_prediction"],
        model_provenance=pred_res["model_provenance"],
        model_version=pred_res["model_version"],
        fuel_penalty_s=pred_res["fuel_penalty_s"],
        pace_prior_type=pred_res["pace_prior_type"]
    )

@router.post("/predict/quickml")
@router.post("/models/predict/quickml")
def predict_via_catalyst_quickml(
    payload: Dict[str, Any],
    authorization: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """Forward prediction request to Zoho Catalyst QuickML deployed endpoint.
    Falls back to local model if key or OAuth token is not configured or unavailable.
    Never exposes or logs credentials.
    """
    quickml_key = os.getenv("QUICKML_ENDPOINT_KEY", "").strip()
    if quickml_key:
        headers = {
            "X-QUICKML-ENDPOINT-KEY": quickml_key,
            "CATALYST-ORG": CATALYST_ORG,
            "Environment": CATALYST_ENV,
            "Content-Type": "application/json"
        }
        if authorization and isinstance(authorization, str):
            headers["Authorization"] = authorization

        try:
            resp = requests.post(QUICKML_URL, headers=headers, json=payload, timeout=8)
            if resp.status_code == 200:
                return {
                    "source": "zoho_catalyst_quickml",
                    "status": "success",
                    "quickml_response": resp.json()
                }
            else:
                logger.info(f"QuickML returned HTTP status {resp.status_code}")
        except Exception as e:
            logger.warning(f"QuickML endpoint request failed: {type(e).__name__}")
    else:
        logger.info("QUICKML_ENDPOINT_KEY not set in environment. Falling back cleanly to local champion model.")

    # Fallback to local champion model
    data_row = payload.get("data", payload)
    if isinstance(data_row, list) and len(data_row) > 0:
        data_row = data_row[0]
    circ = str(data_row.get("circuit_id", "bahrain"))
    drv = str(data_row.get("driver", "VER"))
    team = data_row.get("team")
    comp = str(data_row.get("compound", "MEDIUM"))
    lap_n = int(data_row.get("lap_number", 15))
    tyre_l = int(data_row.get("tyre_life", 10))

    pred_res = lap_model.predict_lap(
        circuit_id=circ,
        driver=drv,
        team=team,
        compound=comp,
        lap_number=lap_n,
        tyre_life=tyre_l
    )

    pred_s = float(pred_res["predicted_lap_time_s"])
    mins = int(pred_s // 60)
    secs = pred_s % 60
    formatted = f"{mins}:{secs:06.3f}"

    return {
        "source": "local_champion_model_fallback",
        "status": "fallback_active",
        "predicted_lap_time_s": round(pred_s, 3),
        "formatted_lap_time": formatted,
        "is_ml_prediction": pred_res.get("is_ml_prediction", True),
        "model_provenance": pred_res.get("model_provenance", "HistGradientBoostingRegressor"),
        "model_version": pred_res.get("model_version", "2.2.0"),
        "driver": drv,
        "team": pred_res.get("team", team),
        "compound": comp,
        "circuit_id": circ,
        "note": "QuickML cloud endpoint bypassed or unavailable. Served via local HistGradientBoosting model."
    }
