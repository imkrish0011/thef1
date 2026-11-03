"""Strategy Simulation & Optimization API Route."""
from typing import Any, List, Dict, Optional
from fastapi import APIRouter, HTTPException
from ml.src.f1_strategy.config import CIRCUIT_DATABASE
from ml.src.f1_strategy.provenance import aggregate_provenance, component_statuses, HEURISTIC_SIMULATION, EMPIRICAL_MODEL, LIVE_ML_MODEL
from app.container import container
from app.schemas.strategy import (
    SimulateRequest,
    SimulateResponse,
    StrategyAlternativeDto,
    UndercutRequest,
    UndercutResponse,
    SafetyCarRequest,
    SafetyCarResponse
)

router = APIRouter(tags=["Strategy Simulator"])

@router.post("/strategy/simulate", response_model=SimulateResponse)
def simulate_strategy(req: SimulateRequest):
    """Run multi-stop candidate simulations and return optimal ranked strategies."""
    simulator = container.get_simulator()
    circ_info = CIRCUIT_DATABASE.get(req.circuit_id.lower())
    if not circ_info:
        # Fallback default
        circ_name = req.circuit_id.replace("_", " ").title()
        total_laps = req.total_laps or 57
    else:
        circ_name = circ_info["name"]
        total_laps = req.total_laps or circ_info["total_laps"]

    season = req.season or 2024
    if req.reg_era:
        reg_era = req.reg_era
    elif season >= 2026:
        reg_era = "active_aero_2026"
    elif season >= 2022:
        reg_era = "ground_effect_18in"
    else:
        reg_era = "turbo_hybrid_13in"

    from ml.src.f1_strategy.features.builder import normalize_team_name
    resolved_team = normalize_team_name(req.team, req.driver, season=season)
    sc_type = getattr(req, "sc_type", "FULL_SC") or "FULL_SC"

    try:
        ranked_strategies = simulator.optimize_strategies(
            circuit_id=req.circuit_id,
            total_laps=total_laps,
            driver=req.driver,
            team=resolved_team,
            season=season,
            reg_era=reg_era,
            start_compound=req.start_compound,
            available_compounds=req.available_compounds,
            weather=req.weather,
            track_temp=req.track_temp,
            sc_probability=req.sc_probability,
            traffic_penalty=req.traffic_penalty,
            sc_start_lap=req.sc_start_lap,
            sc_end_lap=req.sc_end_lap,
            sc_duration_laps=req.sc_duration_laps,
            sc_type=sc_type
        )

        if not ranked_strategies:
            raise HTTPException(status_code=400, detail="No feasible strategy could be found with the given constraints.")

        top_strat = ranked_strategies[0]
        optimal_window = tuple(top_strat["pit_window_optimal"])

        is_ml = bool(simulator.lap_time_model and simulator.lap_time_model.is_fitted)
        champ_name = getattr(simulator.lap_time_model, "metadata", {}).get("model_type", "HistGradientBoostingRegressor") if is_ml else "PhysicsFallback"
        m_version = getattr(simulator.lap_time_model, "metadata", {}).get("version", "2.2.0")
        fb_reason = getattr(simulator.lap_time_model, "load_error", None) if not is_ml else None

        components_provenance = top_strat.get("components_provenance") or component_statuses(
            lap_ml=is_ml,
            degradation_empirical=bool(getattr(simulator.deg_model, "is_fitted", False)),
            pit_empirical=bool(getattr(simulator.pit_model, "metadata", {})),
        )
        strategy_provenance = top_strat.get("provenance") or aggregate_provenance(components_provenance)

        # Enrich component provenance across each candidate alternative
        for s in ranked_strategies:
            s["is_ml_powered"] = is_ml
            s["is_offline_fallback"] = not is_ml
            s["model_provenance"] = champ_name if is_ml else "PhysicsFallbackSimulation"
            s["model_version"] = m_version
            s["fallback_reason"] = fb_reason
            s["prediction_source"] = strategy_provenance
            s["components_provenance"] = s.get("components_provenance") or components_provenance
            s["provenance"] = s.get("provenance") or strategy_provenance

        # Determine weather provenance
        is_neutral = (req.weather.upper() in ("DRY", "CLEAR") and abs(req.track_temp - 33.0) < 0.1)
        w_source = "neutral_baseline" if is_neutral else "pre_race_snapshot"
        w_imputed = is_neutral
        w_conf = 0.85 if is_neutral else 0.95

        return SimulateResponse(
            circuit_id=req.circuit_id,
            circuit_name=circ_name,
            total_laps=total_laps,
            driver=req.driver,
            team=resolved_team,
            season=season,
            reg_era=reg_era,
            weather=req.weather,
            track_temp=req.track_temp,
            sc_probability=req.sc_probability,
            strategies=ranked_strategies,
            optimal_pit_window=optimal_window,
            recommended_strategy_id=top_strat["id"],
            candidates_evaluated=top_strat.get("candidates_evaluated"),
            search_resolution_laps=top_strat.get("search_resolution_laps", 1.0),
            search_method=top_strat.get("search_method", "coarse_to_fine_lattice"),
            coarse_grid_step_laps=top_strat.get("coarse_grid_step_laps", 2),
            local_refinement_step_laps=top_strat.get("local_refinement_step_laps", 1),
            local_refinement_radius_laps=top_strat.get("local_refinement_radius_laps", 2),
            is_exhaustive=top_strat.get("is_exhaustive", False),
            search_runtime_ms=top_strat.get("search_runtime_ms"),
            sc_model="heuristic_phase_prior",
            sc_model_provenance="HEURISTIC_DOMAIN_PRIOR",
            sc_type=sc_type,
            is_ml_prediction=is_ml,
            is_offline_fallback=not is_ml,
            model_provenance=f"HybridSimulation ({champ_name} + empirical/heuristic components)",
            model_version=m_version,
            fallback_reason=fb_reason,
            prediction_source=strategy_provenance,
            provenance=strategy_provenance,
            components_provenance=components_provenance,
            weather_source=w_source,
            is_weather_imputed=w_imputed,
            weather_confidence=w_conf
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")

@router.post("/strategy/undercut", response_model=UndercutResponse)
def simulate_undercut_endpoint(req: UndercutRequest):
    """Simulate undercut vs overcut feasibility against a competitor car ahead."""
    simulator = container.get_simulator()
    try:
        res = simulator.simulate_undercut(
            circuit_id=req.circuit_id,
            current_lap=req.current_lap,
            gap_to_target_s=req.gap_to_target_s,
            current_compound=req.current_compound,
            new_compound=req.new_compound,
            target_compound=req.target_compound,
            target_tyre_age=req.target_tyre_age,
            track_temp=req.track_temp
        )
        res["is_ml_prediction"] = False
        res["is_offline_fallback"] = False
        res["model_provenance"] = "EmpiricalOutlapDifferential"
        res["model_version"] = getattr(simulator.lap_time_model, "metadata", {}).get("version", "UNAVAILABLE")
        res["fallback_reason"] = None
        res["prediction_source"] = "EMPIRICAL_PACE_DIFFERENTIAL"
        return UndercutResponse(**res)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Undercut simulation failed: {str(e)}")

@router.post("/strategy/safety-car", response_model=SafetyCarResponse)
def simulate_safety_car_endpoint(req: SafetyCarRequest):
    """Simulate Safety Car deployment scenario and evaluate pit window advantage."""
    simulator = container.get_simulator()
    try:
        res = simulator.simulate_sc_scenario(
            circuit_id=req.circuit_id,
            normal_strategy={"pit_laps": [req.scheduled_pit_lap]},
            sc_lap=req.sc_lap,
            sc_duration_laps=req.sc_duration_laps,
            sc_type=getattr(req, "sc_type", "FULL_SC")
        )
        res["is_ml_prediction"] = False
        res["is_offline_fallback"] = False
        res["model_provenance"] = "HeuristicRacePhasePrior"
        res["model_version"] = "2.2.0"
        res["fallback_reason"] = None
        res["prediction_source"] = "HEURISTIC_DOMAIN_PRIOR"
        return SafetyCarResponse(**res)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Safety Car simulation failed: {str(e)}")

class CustomStrategyRequest(SimulateRequest):
    custom_stints: list[dict[str, Any]] = []

@router.post("/strategy/evaluate-custom")
def evaluate_custom_strategy(req: CustomStrategyRequest):
    """Evaluate a user-defined custom stint strategy with exact lap-by-lap simulation."""
    simulator = container.get_simulator()
    from ml.src.f1_strategy.simulation.engine import StintPlan, format_seconds
    from ml.src.f1_strategy.config import CIRCUIT_DATABASE

    circ_info = CIRCUIT_DATABASE.get(req.circuit_id.lower())
    total_laps = req.total_laps or (circ_info["total_laps"] if circ_info else 57)

    stints: list[StintPlan] = []
    current_lap = 1
    for s in req.custom_stints:
        laps_in_stint = int(s.get("laps", 20))
        stints.append(StintPlan(
            compound=str(s.get("compound", "MEDIUM")).upper(),
            laps=laps_in_stint,
            start_lap=current_lap,
            end_lap=current_lap + laps_in_stint - 1,
            tyre_age_start=int(s.get("tyre_age_start", 1))
        ))
        current_lap += laps_in_stint

    # Validate FIA sporting regulation compliance
    is_valid, validation_msg = simulator.optimizer.validate_candidate(stints, total_laps, req.weather)

    total_time_s, lap_records, metadata = simulator.simulate_lap_by_lap(
        circuit_id=req.circuit_id,
        stints=stints,
        total_laps=total_laps,
        driver=req.driver,
        team=req.team,
        season=req.season or 2024,
        weather=req.weather,
        track_temp=req.track_temp,
        traffic_penalty=req.traffic_penalty
    )

    components = metadata.get("components_provenance", {})
    return {
        "circuit_id": req.circuit_id,
        "driver": req.driver,
        "total_laps": total_laps,
        "is_fia_compliant": is_valid,
        "fia_validation_message": validation_msg,
        "total_time_s": round(total_time_s, 3),
        "formatted_total_time": format_seconds(total_time_s),
        "fuel_corrected_pace_avg": round(total_time_s / max(1, total_laps), 3),
        "stops": max(0, len(stints) - 1),
        "stints": [
            {
                "stint_num": i + 1,
                "compound": st.compound,
                "laps": st.laps,
                "start_lap": st.start_lap,
                "end_lap": st.end_lap
            }
            for i, st in enumerate(stints)
        ],
        "is_ml_prediction": metadata.get("is_ml_prediction", True),
        "provenance": metadata.get("provenance", aggregate_provenance(components)),
        "data_provenance": metadata.get("provenance", aggregate_provenance(components)),
        "components_provenance": components,
        "lap_records": lap_records,
        "calculation_status": "COMPLETED"
    }
