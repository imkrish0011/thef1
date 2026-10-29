"""Health check and readiness endpoints for F1 Strategy API."""
from datetime import datetime, timezone
from fastapi import APIRouter
from ml.src.f1_strategy.config import DATA_DIR, RAW_DIR, PROCESSED_DIR, MODELS_DIR

router = APIRouter(tags=["Health"])

@router.get("/health")
def get_health():
    return {
        "status": "ok",
        "service": "f1-strategy-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    }

@router.get("/ready")
def get_readiness():
    has_raw = RAW_DIR.exists() and any(RAW_DIR.iterdir())
    has_processed = PROCESSED_DIR.exists() and any(PROCESSED_DIR.iterdir())
    has_models = (MODELS_DIR / "lap_time_model.joblib").exists() or (MODELS_DIR / "degradation_model.joblib").exists()

    return {
        "status": "ready" if (has_processed or has_models) else "initializing",
        "storage": {
            "data_dir": str(DATA_DIR),
            "has_raw_data": has_raw,
            "has_processed_data": has_processed,
            "has_trained_models": has_models
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
