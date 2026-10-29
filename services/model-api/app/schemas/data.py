"""Pydantic schemas for circuits, events, drivers, lap timing, and ingestion."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class CircuitDto(BaseModel):
    id: str
    name: str
    location: str
    country: str
    total_laps: int
    pit_loss_green: float
    pit_loss_sc: float
    base_laptime: float
    overtake_difficulty: str
    degradation_severity: str
    latitude: float
    longitude: float

class DriverDto(BaseModel):
    code: str
    number: str
    name: str
    team: str

class EventSummaryDto(BaseModel):
    season: int
    round: int
    event_name: str
    circuit_id: str
    status: str
    laps_recorded: int

class LapTimingDto(BaseModel):
    lap_number: int
    driver: str
    lap_time_s: Optional[float] = None
    stint: int
    compound: str
    tyre_life: Optional[int] = None
    track_status: str
    is_pit_in_lap: bool
    is_pit_out_lap: bool
    is_safety_car: bool
    is_vsc: bool

class IngestionStatusDto(BaseModel):
    total_events_recorded: int
    successful_events: int
    failed_events: int
    sources: Dict[str, Any]
    last_updated: Optional[str] = None
