"""Pydantic schemas for ML model statuses and degradation curves."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class ModelStatusDto(BaseModel):
    model_name: str
    status: str
    version: str
    last_trained: Optional[str] = None
    metrics: Dict[str, Any]

class DegradationPointDto(BaseModel):
    tyre_age: int
    pace_delta_s: float
    wear_loss_s: float
    grip_percentage: float
    is_cliff: bool

class DegradationResponseDto(BaseModel):
    compound: str
    circuit_id: str
    track_temp: float
    curve: List[DegradationPointDto]

class AllModelsStatusResponse(BaseModel):
    models: List[ModelStatusDto]
    all_ready: bool
