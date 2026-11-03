"""Pydantic schemas for race strategy requests and predictions."""
from typing import List, Optional, Tuple, Dict, Any
from pydantic import BaseModel, Field

class StintDto(BaseModel):
    compound: str = Field(..., description="Tyre compound: SOFT, MEDIUM, HARD, INTERMEDIATE, WET")
    laps: int = Field(..., description="Number of laps in this stint", ge=1)
    start_lap: int = Field(..., description="Race lap number stint commences")
    end_lap: int = Field(..., description="Race lap number stint concludes")
    tyre_age_start: int = Field(1, description="Tyre age at start of stint")

class StrategyAlternativeDto(BaseModel):
    id: str
    name: str
    rank: int
    is_recommended: bool
    stops: int
    stints: List[StintDto]
    pit_laps: List[int]
    total_time_s: float
    formatted_total_time: str
    time_delta_to_leader_s: float
    fuel_corrected_pace_avg: float
    pit_window_optimal: Tuple[int, int]
    risk_level: str
    explanation: str
    is_ml_powered: bool = True
    is_offline_fallback: bool = False
    model_provenance: str = "HistGradientBoostingRegressor"
    model_version: str = "2.2.0"
    fallback_reason: Optional[str] = None
    prediction_source: str = "HYBRID_SIMULATION"
    components_provenance: Optional[Dict[str, str]] = None
    clean_total_time_s: Optional[float] = None
    expected_sc_discount_s: Optional[float] = None
    sc_scenario_time_s: Optional[float] = None
    search_resolution_laps: Optional[float] = 1.0
    candidates_evaluated: Optional[int] = None
    search_method: Optional[str] = "coarse_to_fine_lattice"
    coarse_grid_step_laps: Optional[int] = 2
    local_refinement_step_laps: Optional[int] = 1
    local_refinement_radius_laps: Optional[int] = 2
    is_exhaustive: Optional[bool] = False
    search_runtime_ms: Optional[float] = None
    sc_type: Optional[str] = "FULL_SC"
    provenance: str = "UNAVAILABLE"
    lap_records: Optional[List[Dict[str, Any]]] = None

class SimulateRequest(BaseModel):
    circuit_id: str = Field("bahrain", description="Circuit ID key e.g. bahrain, silverstone, monza")
    total_laps: Optional[int] = Field(None, description="Total race laps (defaults to circuit official laps)")
    driver: str = Field("VER", description="3-letter driver code e.g. VER, HAM, NOR")
    team: Optional[str] = Field(None, description="Constructor team name (resolved from driver code if omitted)")
    season: Optional[int] = Field(None, description="Championship season (defaults to 2024 or active season)")
    reg_era: Optional[str] = Field(None, description="Regulation era e.g. ground_effect_18in, active_aero_2026")
    start_compound: str = Field("MEDIUM", description="Starting tyre compound")
    available_compounds: Optional[List[str]] = Field(None, description="Available compounds for selection")
    weather: str = Field("DRY", description="Weather condition: DRY, LIGHT_RAIN, HEAVY_RAIN")
    track_temp: float = Field(33.0, description="Track surface temperature in Celsius")
    sc_probability: float = Field(0.20, description="Safety car probability between 0.0 and 1.0", ge=0.0, le=1.0)
    traffic_penalty: float = Field(0.0, description="Traffic factor between 0.0 and 1.0", ge=0.0, le=1.0)
    sc_start_lap: Optional[int] = Field(None, description="Known or hypothetical Safety Car start lap")
    sc_end_lap: Optional[int] = Field(None, description="Known or hypothetical Safety Car end lap")
    sc_duration_laps: Optional[int] = Field(None, description="Expected or known Safety Car duration in laps")
    sc_type: str = Field("FULL_SC", description="Neutralization type: FULL_SC or VSC")

class SimulateResponse(BaseModel):
    circuit_id: str
    circuit_name: str
    total_laps: int
    driver: str
    team: str
    season: int
    reg_era: str
    weather: str
    track_temp: float
    sc_probability: float
    strategies: List[StrategyAlternativeDto]
    optimal_pit_window: Tuple[int, int]
    recommended_strategy_id: str
    candidates_evaluated: Optional[int] = None
    search_resolution_laps: Optional[float] = None
    search_method: Optional[str] = "coarse_to_fine_lattice"
    coarse_grid_step_laps: Optional[int] = None
    local_refinement_step_laps: Optional[int] = 1
    local_refinement_radius_laps: Optional[int] = None
    is_exhaustive: Optional[bool] = False
    search_runtime_ms: Optional[float] = None
    sc_type: Optional[str] = "FULL_SC"
    sc_model: Optional[str] = "heuristic_phase_prior"
    sc_model_provenance: Optional[str] = "HEURISTIC_DOMAIN_PRIOR"
    is_ml_prediction: bool = True
    is_offline_fallback: bool = False
    model_provenance: str = "HistGradientBoostingRegressor"
    model_version: str = "2.2.0"
    fallback_reason: Optional[str] = None
    prediction_source: str = "LIVE_APPSAIL_ML"
    provenance: str = "UNAVAILABLE"
    components_provenance: Optional[Dict[str, str]] = None
    weather_source: Optional[str] = "neutral_baseline"
    is_weather_imputed: Optional[bool] = False
    weather_confidence: Optional[float] = 1.0
    p10_lap_time_s: Optional[float] = None
    p50_lap_time_s: Optional[float] = None
    p90_lap_time_s: Optional[float] = None
    uncertainty_window_s: Optional[float] = None
    calibration_status: Optional[str] = None
    calibration_sample_count: Optional[int] = None

class LapPredictionRequest(BaseModel):
    circuit_id: str = Field("bahrain", description="Circuit identifier e.g. bahrain, silverstone")
    driver: str = Field("VER", description="3-letter driver code")
    team: Optional[str] = Field(None, description="Team name (auto-resolved from driver if omitted)")
    compound: str = Field("MEDIUM", description="Tyre compound: SOFT, MEDIUM, HARD, INTERMEDIATE, WET")
    lap_number: int = Field(1, description="Race lap number", ge=1)
    tyre_life: int = Field(1, description="Current tyre age in laps", ge=1)
    stint: int = Field(1, description="Stint index", ge=1)
    total_laps: Optional[int] = Field(None, description="Total race distance in laps")
    air_temp: float = Field(25.0, description="Ambient air temperature in Celsius")
    track_temp: float = Field(33.0, description="Track surface temperature in Celsius")
    rainfall: int = Field(0, description="0=Dry, 1=Rain")
    season: int = Field(2024, description="Championship season")
    reg_era: Optional[str] = Field(None, description="Regulation era e.g. ground_effect_18in, active_aero_2026")
    clean_pace_rolling: Optional[float] = Field(None, description="Recent observed green-flag pace in seconds")

class LapPredictionResponse(BaseModel):
    predicted_lap_time_s: float
    formatted_lap_time: str
    circuit_id: str
    driver: str
    team: str
    compound: str
    lap_number: int
    tyre_life: int
    total_laps: int
    season: int
    reg_era: str
    is_ml_prediction: bool
    is_offline_fallback: bool = False
    model_provenance: str
    model_version: str
    fallback_reason: Optional[str] = None
    prediction_source: str = "LIVE_LOCAL_CHAMPION_ML"
    fuel_penalty_s: float
    pace_prior_type: str
    weather_source: Optional[str] = "neutral_baseline"
    is_weather_imputed: Optional[bool] = False
    weather_confidence: Optional[float] = 1.0
    p10_lap_time_s: Optional[float] = None
    p50_lap_time_s: Optional[float] = None
    p90_lap_time_s: Optional[float] = None
    uncertainty_window_s: Optional[float] = None
    calibration_status: Optional[str] = None
    calibration_sample_count: Optional[int] = None

class UndercutRequest(BaseModel):
    circuit_id: str = "bahrain"
    current_lap: int = 22
    gap_to_target_s: float = 1.2
    current_compound: str = "MEDIUM"
    new_compound: str = "HARD"
    target_compound: str = "MEDIUM"
    target_tyre_age: int = 22
    track_temp: float = 33.0

class UndercutResponse(BaseModel):
    circuit_id: str
    current_lap: int
    gap_to_target_s: float
    fresh_tyre_pace_advantage_s: float
    net_undercut_delta_s: float
    undercut_successful: bool
    confidence_pct: Optional[float] = None
    confidence_available: bool = False
    confidence_method: Optional[str] = None
    scenario_range_s: Optional[Tuple[float, float]] = None
    recommendation: str
    is_ml_prediction: bool = False
    is_offline_fallback: bool = False
    model_provenance: str = "EmpiricalOutlapDifferential"
    model_version: str = "2.2.0"
    fallback_reason: Optional[str] = None
    prediction_source: str = "EMPIRICAL_PACE_DIFFERENTIAL"

class SafetyCarRequest(BaseModel):
    circuit_id: str = "bahrain"
    sc_lap: int = 22
    sc_duration_laps: int = 3
    scheduled_pit_lap: int = 25
    sc_type: str = Field("FULL_SC", description="Neutralization type: FULL_SC or VSC")

class SafetyCarResponse(BaseModel):
    circuit_id: str
    safety_car_lap: int
    sc_duration_laps: int
    sc_type: str = "FULL_SC"
    sc_model_provenance: str = "HEURISTIC_DOMAIN_PRIOR"
    is_ml_prediction: bool = False
    is_offline_fallback: bool = False
    model_provenance: str = "HeuristicRacePhasePrior"
    model_version: str = "2.2.0"
    fallback_reason: Optional[str] = None
    prediction_source: str = "HEURISTIC_DOMAIN_PRIOR"
    green_flag_pit_loss_s: float
    safety_car_pit_loss_s: float
    pit_window_time_savings_s: float
    laps_to_scheduled_pit: int
    should_pit_under_sc: bool
    recommendation: str
    net_advantage_s: float
