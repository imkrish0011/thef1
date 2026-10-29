"""Strategy Simulation & Optimization API Route."""
from fastapi import APIRouter, HTTPException
from ml.src.f1_strategy.simulation.engine import RaceSimulator
from ml.src.f1_strategy.config import CIRCUIT_DATABASE
from app.schemas.strategy import (
    SimulateRequest,
    SimulateResponse,
    StrategyAlternativeDto
)

router = APIRouter(tags=["Strategy Simulator"])

simulator = RaceSimulator()

@router.post("/strategy/simulate", response_model=SimulateResponse)
def simulate_strategy(req: SimulateRequest):
    """Run multi-stop candidate simulations and return optimal ranked strategies."""
    circ_info = CIRCUIT_DATABASE.get(req.circuit_id.lower())
    if not circ_info:
        # Fallback default
        circ_name = req.circuit_id.replace("_", " ").title()
        total_laps = req.total_laps or 57
    else:
        circ_name = circ_info["name"]
        total_laps = req.total_laps or circ_info["total_laps"]

    try:
        ranked_strategies = simulator.optimize_strategies(
            circuit_id=req.circuit_id,
            total_laps=total_laps,
            driver=req.driver,
            start_compound=req.start_compound,
            available_compounds=req.available_compounds,
            weather=req.weather,
            track_temp=req.track_temp,
            sc_probability=req.sc_probability,
            traffic_penalty=req.traffic_penalty
        )

        if not ranked_strategies:
            raise HTTPException(status_code=400, detail="No feasible strategy could be found with the given constraints.")

        top_strat = ranked_strategies[0]
        optimal_window = tuple(top_strat["pit_window_optimal"])

        return SimulateResponse(
            circuit_id=req.circuit_id,
            circuit_name=circ_name,
            total_laps=total_laps,
            driver=req.driver,
            weather=req.weather,
            track_temp=req.track_temp,
            strategies=ranked_strategies,
            optimal_pit_window=optimal_window,
            recommended_strategy_id=top_strat["id"]
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")
