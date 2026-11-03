"""Shared provenance vocabulary and aggregation helpers.

These values describe the calculation that actually produced a result.  They
are deliberately separate from HTTP status and from model class names.
"""

from __future__ import annotations

from typing import Dict, Iterable


LIVE_ML_MODEL = "LIVE_ML_MODEL"
EMPIRICAL_MODEL = "EMPIRICAL_MODEL"
HEURISTIC_SIMULATION = "HEURISTIC_SIMULATION"
ILLUSTRATIVE_DEMO = "ILLUSTRATIVE_DEMO"
UNAVAILABLE = "UNAVAILABLE"
MIXED = "MIXED"


def aggregate_provenance(components: Dict[str, str]) -> str:
    """Return one honest strategy-level status for component statuses."""
    statuses = {str(value) for value in components.values() if value}
    if not statuses:
        return UNAVAILABLE
    if len(statuses) == 1:
        return next(iter(statuses))
    return MIXED


def component_statuses(*, lap_ml: bool, degradation_empirical: bool, pit_empirical: bool) -> Dict[str, str]:
    """Build the standard component status map used by simulation responses."""
    return {
        "lap_time_model": LIVE_ML_MODEL if lap_ml else HEURISTIC_SIMULATION,
        "degradation_model": EMPIRICAL_MODEL if degradation_empirical else HEURISTIC_SIMULATION,
        "pit_loss_model": EMPIRICAL_MODEL if pit_empirical else HEURISTIC_SIMULATION,
        "weather_model": HEURISTIC_SIMULATION,
        "traffic_model": HEURISTIC_SIMULATION,
        "track_evolution_model": HEURISTIC_SIMULATION,
        "safety_car_model": HEURISTIC_SIMULATION,
        "strategy_optimizer": HEURISTIC_SIMULATION,
    }
