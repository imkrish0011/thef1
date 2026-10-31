"""Health check and readiness endpoints for F1 Strategy API."""
from datetime import datetime, timezone
from fastapi import APIRouter
from app.readiness import get_detailed_readiness

router = APIRouter(tags=["Health"])


@router.get("/health")
def get_health():
    """Confirms API server reachability and process responsiveness.
    Does NOT claim that ML models are loaded in memory.
    """
    return {
        "status": "ok",
        "service": "f1-strategy-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "2.2.0"
    }


@router.get("/ready")
def get_readiness():
    """Multi-stage readiness assessment.
    Verifies disk presence, in-memory loading, feature mappings, and live inference smoke test.
    """
    return get_detailed_readiness()
