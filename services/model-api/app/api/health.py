"""Health check and readiness endpoints for F1 Strategy API."""
import json
from datetime import datetime, timezone
from fastapi import APIRouter
from ml.src.f1_strategy.config import DATA_DIR, RAW_DIR, PROCESSED_DIR, MODELS_DIR

router = APIRouter(tags=["Health"])

REQUIRED_MODEL_ARTIFACTS = [
    "lap_time_model.joblib",
    "lap_time_model_meta.json",
    "degradation_model.joblib",
    "degradation_model_meta.json",
    "pit_loss_model_meta.json",
    "evaluation_summary.json",
    "model_registry.json",
]


@router.get("/health")
def get_health():
    return {
        "status": "ok",
        "service": "f1-strategy-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "2.2.0"
    }


@router.get("/ready")
def get_readiness():
    has_raw = RAW_DIR.exists() and any(RAW_DIR.iterdir())
    has_processed = PROCESSED_DIR.exists() and any(PROCESSED_DIR.iterdir())
    artifacts = {name: (MODELS_DIR / name).exists() for name in REQUIRED_MODEL_ARTIFACTS}
    has_models = all(artifacts.values())

    model_version = "UNAVAILABLE"
    clean_samples = None
    summary_available = (MODELS_DIR / "evaluation_summary.json").exists()
    if summary_available:
        try:
            with open(MODELS_DIR / "evaluation_summary.json", "r", encoding="utf-8") as f:
                summary = json.load(f)
            lap_meta = summary.get("lap_time_prediction", {}) or {}
            model_version = lap_meta.get("model_version", "UNAVAILABLE")
            clean_samples = lap_meta.get("total_clean_samples")
        except Exception:
            summary_available = False

    ready = has_models and summary_available
    return {
        "status": "ready" if ready else "initializing",
        "storage": {
            "data_dir": str(DATA_DIR),
            "has_raw_data": has_raw,
            "has_processed_data": has_processed,
            "has_trained_models": has_models
        },
        "model_artifacts": artifacts,
        "model_version": model_version,
        "clean_samples": clean_samples,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
