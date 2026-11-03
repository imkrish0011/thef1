"""Model Status, Inference, and Degradation Curve Endpoints."""
import os
import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
import requests
from fastapi import APIRouter, HTTPException, Query, Header

from ml.src.f1_strategy.config import MODELS_DIR, CIRCUIT_DATABASE
from app.container import container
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

lap_model, deg_model, pit_model = container.get_models()

from app.readiness import get_models_status_payload

@router.get("/models/status")
def get_models_status():
    """Retrieve operational status, versioning, and validation metrics for all 4 models.
    Strictly verifies artifact presence on disk, in-memory loading, and live inference.
    """
    return get_models_status_payload()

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
    is_fitted = getattr(deg_model, "is_fitted", False)
    return {
        "compound": compound.upper(),
        "circuit_id": circuit_id,
        "track_temp": track_temp,
        "is_offline_fallback": not is_fitted,
        "provenance": "LIVE_APPSAIL_ML" if is_fitted else "PHYSICS_FALLBACK",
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

    calibration = getattr(lap_model, "calibration", None)
    interval_status = "UNAVAILABLE"
    interval_sample_count = None
    p10 = p50 = p90 = None
    interval_width = None
    if calibration and pred_res.get("is_ml_prediction"):
        from ml.src.f1_strategy.models.calibration import choose_quantiles
        quantiles = choose_quantiles(
            calibration,
            compound=req.compound,
            circuit=req.circuit_id,
        )
        p10 = round(pred_s + float(quantiles["q10_residual_s"]), 3)
        p50 = round(pred_s + float(quantiles["q50_residual_s"]), 3)
        p90 = round(pred_s + float(quantiles["q90_residual_s"]), 3)
        interval_width = round(p90 - p10, 3)
        interval_status = "CALIBRATED_RESIDUAL_QUANTILES"
        interval_sample_count = int(quantiles["sample_count"])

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
        is_offline_fallback=pred_res.get("is_offline_fallback", not pred_res["is_ml_prediction"]),
        model_provenance=pred_res["model_provenance"],
        model_version=pred_res["model_version"],
        fallback_reason=pred_res.get("fallback_reason"),
        prediction_source=pred_res.get("prediction_source", "LIVE_LOCAL_CHAMPION_ML"),
        fuel_penalty_s=pred_res["fuel_penalty_s"],
        pace_prior_type=pred_res["pace_prior_type"],
        weather_source="neutral_baseline" if (req.rainfall == 0 and abs(req.track_temp - 33.0) < 0.1) else "pre_race_snapshot",
        is_weather_imputed=(req.rainfall == 0 and abs(req.track_temp - 33.0) < 0.1),
        weather_confidence=0.85 if (req.rainfall == 0 and abs(req.track_temp - 33.0) < 0.1) else 0.95,
        p10_lap_time_s=p10,
        p50_lap_time_s=p50,
        p90_lap_time_s=p90,
        uncertainty_window_s=interval_width,
        calibration_status=interval_status,
        calibration_sample_count=interval_sample_count,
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
                    "is_ml_prediction": True,
                    "is_offline_fallback": False,
                    "prediction_source": "ZOHO_CATALYST_QUICKML_CLOUD",
                    "model_provenance": "ZohoCatalystQuickML",
                    "model_version": "2.2.0",
                    "fallback_reason": None,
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
        "is_offline_fallback": pred_res.get("is_offline_fallback", False),
        "model_provenance": pred_res.get("model_provenance", "HistGradientBoostingRegressor"),
        "model_version": pred_res.get("model_version", "2.2.0"),
        "fallback_reason": "QUICKML_ENDPOINT_KEY unconfigured; served via local champion model",
        "prediction_source": "LOCAL_CHAMPION_FALLBACK",
        "driver": drv,
        "team": pred_res.get("team", team),
        "compound": comp,
        "circuit_id": circ,
        "note": "QuickML cloud endpoint bypassed or unavailable. Served via local HistGradientBoosting model."
    }
