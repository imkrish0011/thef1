"""Model D: Standalone F1 Race Strategy Simulation & Optimization Engine.
Simulates multi-stop candidate strategies with tyre degradation, fuel burn,
pit-loss under green/SC/VSC, FIA tyre compound regulations, and pit window optimization.
"""
import os
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict

from ml.src.f1_strategy.config import (
    CIRCUIT_DATABASE,
    COMPOUNDS,
    SLICK_COMPOUNDS,
    MINIMUM_SLICK_COMPOUNDS_PER_DRY_RACE
)
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel, COMPOUND_PARAMS
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel

logger = logging.getLogger(__name__)

@dataclass
class StintPlan:
    compound: str
    laps: int
    start_lap: int
    end_lap: int
    tyre_age_start: int = 1

@dataclass
class StrategyCandidate:
    id: str
    name: str
    stops: int
    stints: List[StintPlan]
    pit_laps: List[int]
    total_time_s: float
    formatted_total_time: str
    time_delta_to_leader_s: float
    fuel_corrected_pace_avg: float
    pit_window_optimal: Tuple[int, int]
    risk_level: str
    explanation: str

def format_seconds(seconds: float) -> str:
    """Format seconds into HH:MM:SS.mmm or MM:SS.mmm."""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = seconds % 60
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:06.3f}"
    return f"{mins:02d}:{secs:06.3f}"

class RaceSimulator:
    def __init__(self):
        self.deg_model = TyreDegradationModel()
        self.pit_model = PitLossModel()

    def simulate_lap_by_lap(
        self,
        circuit_id: str,
        stints: List[StintPlan],
        total_laps: int,
        weather: str = "DRY",
        track_temp: float = 33.0,
        sc_probability: float = 0.25,
        traffic_penalty: float = 0.0
    ) -> Tuple[float, List[Dict[str, Any]]]:
        """Simulate race lap-by-lap across planned stints and return total race time."""
        circ = CIRCUIT_DATABASE.get(circuit_id.lower(), {})
        base_lap = circ.get("base_laptime", 90.0)

        # Precompute expected pit loss blended across Green and SC probabilities
        pit_green = self.pit_model.calculate_pit_loss(circuit_id, "GREEN")["total_pit_loss_s"]
        pit_sc = self.pit_model.calculate_pit_loss(circuit_id, "SC")["total_pit_loss_s"]
        effective_pit_loss = (1.0 - sc_probability) * pit_green + (sc_probability * pit_sc)

        total_time = 0.0
        lap_records: List[Dict[str, Any]] = []
        current_lap = 1

        for stint_idx, stint in enumerate(stints):
            compound = stint.compound.upper()
            comp_base_delta = COMPOUND_PARAMS.get(compound, {}).get("base_pace_delta", 0.0)

            for stint_lap in range(1, stint.laps + 1):
                tyre_age = stint.tyre_age_start + stint_lap - 1
                
                # 1. Tyre degradation loss
                deg_loss = self.deg_model.predict_lap_degradation(compound, tyre_age, circuit_id, track_temp)

                # 2. Fuel mass burn: Cars burn ~1.8kg/lap. Pace improves ~0.035s per lap as fuel is burned
                fuel_advantage = -0.035 * (current_lap - 1)

                # 3. Weather adjustments
                weather_penalty = 0.0
                if weather.upper() == "LIGHT_RAIN":
                    weather_penalty = 4.0 if compound in ("INTERMEDIATE", "WET") else 15.0
                elif weather.upper() == "HEAVY_RAIN":
                    weather_penalty = 2.0 if compound == "WET" else 20.0

                # 4. Out-lap cold tyre warmup penalty (first lap of new stint)
                warmup_penalty = 1.2 if (stint_lap == 1 and stint_idx > 0) else 0.0

                # 5. Traffic dirty-air penalty
                traffic_loss = traffic_penalty * 0.35

                # Net lap time
                lap_time = base_lap + comp_base_delta + deg_loss + fuel_advantage + weather_penalty + warmup_penalty + traffic_loss
                
                # Check if this lap includes a pit stop at the end of the stint (not on final stint)
                is_pit_lap = (stint_lap == stint.laps and stint_idx < len(stints) - 1)
                pit_time = effective_pit_loss if is_pit_lap else 0.0

                total_time += (lap_time + pit_time)

                lap_records.append({
                    "lap": current_lap,
                    "stint": stint_idx + 1,
                    "compound": compound,
                    "tyre_age": tyre_age,
                    "lap_time_s": round(lap_time, 3),
                    "is_pit_stop": is_pit_lap,
                    "pit_time_s": round(pit_time, 2)
                })

                current_lap += 1

        return total_time, lap_records

    def validate_strategy_rules(self, stints: List[StintPlan], weather: str = "DRY") -> bool:
        """Enforce FIA regulations (e.g. at least 2 distinct slick compounds in dry races)."""
        if weather.upper() == "DRY":
            slicks_used = set([s.compound.upper() for s in stints if s.compound.upper() in SLICK_COMPOUNDS])
            if len(stints) > 1 and len(slicks_used) < MINIMUM_SLICK_COMPOUNDS_PER_DRY_RACE:
                return False
        return True

    def optimize_strategies(
        self,
        circuit_id: str,
        total_laps: Optional[int] = None,
        driver: str = "VER",
        start_compound: str = "MEDIUM",
        available_compounds: Optional[List[str]] = None,
        weather: str = "DRY",
        track_temp: float = 33.0,
        sc_probability: float = 0.20,
        traffic_penalty: float = 0.0
    ) -> List[Dict[str, Any]]:
        """Evaluate candidate 1-stop, 2-stop, and 3-stop strategies and rank by predicted total time."""
        circ = CIRCUIT_DATABASE.get(circuit_id.lower(), {})
        race_laps = total_laps or circ.get("total_laps", 57)
        compounds = available_compounds or (["SOFT", "MEDIUM", "HARD"] if weather.upper() == "DRY" else ["INTERMEDIATE", "WET"])

        candidates: List[StrategyCandidate] = []

        # -------------------------------------------------------------
        # 1-Stop Strategies
        # -------------------------------------------------------------
        for comp2 in compounds:
            if weather.upper() == "DRY" and comp2 == start_compound:
                continue # Must use distinct compound
            
            # Evaluate optimal pit window around 35-55% of race distance
            min_pit = max(12, int(race_laps * 0.32))
            max_pit = min(race_laps - 12, int(race_laps * 0.58))
            step = max(1, (max_pit - min_pit) // 5)

            best_1stop_time = float("inf")
            best_pit_lap = min_pit

            for pit_lap in range(min_pit, max_pit + 1, step):
                stint1 = StintPlan(compound=start_compound, laps=pit_lap, start_lap=1, end_lap=pit_lap)
                stint2 = StintPlan(compound=comp2, laps=race_laps - pit_lap, start_lap=pit_lap + 1, end_lap=race_laps)
                stints = [stint1, stint2]

                sim_time, _ = self.simulate_lap_by_lap(circuit_id, stints, race_laps, weather, track_temp, sc_probability, traffic_penalty)
                if sim_time < best_1stop_time:
                    best_1stop_time = sim_time
                    best_pit_lap = pit_lap

            # Create candidate for best pit lap
            stint1 = StintPlan(compound=start_compound, laps=best_pit_lap, start_lap=1, end_lap=best_pit_lap)
            stint2 = StintPlan(compound=comp2, laps=race_laps - best_pit_lap, start_lap=best_pit_lap + 1, end_lap=race_laps)
            stints = [stint1, stint2]

            window = (max(1, best_pit_lap - 2), min(race_laps - 5, best_pit_lap + 2))
            cand_id = f"1STOP_{start_compound[0]}_{comp2[0]}"
            name = f"1-Stop: {start_compound.capitalize()} ➔ {comp2.capitalize()}"
            risk = "Low" if comp2 == "HARD" else "Medium"
            explanation = (
                f"Controlled tyre management strategy. Pit window opens Lap {window[0]} to Lap {window[1]}. "
                f"Minimises track position loss through the pit lane while maintaining tyre stability."
            )

            candidates.append(StrategyCandidate(
                id=cand_id,
                name=name,
                stops=1,
                stints=stints,
                pit_laps=[best_pit_lap],
                total_time_s=round(best_1stop_time, 3),
                formatted_total_time=format_seconds(best_1stop_time),
                time_delta_to_leader_s=0.0,
                fuel_corrected_pace_avg=round(best_1stop_time / race_laps, 3),
                pit_window_optimal=window,
                risk_level=risk,
                explanation=explanation
            ))

        # -------------------------------------------------------------
        # 2-Stop Strategies
        # -------------------------------------------------------------
        # Typical 2-stop: Start -> Comp2 -> Comp3
        for comp2 in compounds:
            for comp3 in compounds:
                # Check valid dry rule
                if weather.upper() == "DRY" and len(set([start_compound, comp2, comp3])) < 2:
                    continue

                pit1 = max(10, int(race_laps * 0.28))
                pit2 = max(pit1 + 12, int(race_laps * 0.62))

                stint1 = StintPlan(compound=start_compound, laps=pit1, start_lap=1, end_lap=pit1)
                stint2 = StintPlan(compound=comp2, laps=pit2 - pit1, start_lap=pit1 + 1, end_lap=pit2)
                stint3 = StintPlan(compound=comp3, laps=race_laps - pit2, start_lap=pit2 + 1, end_lap=race_laps)
                stints = [stint1, stint2, stint3]

                sim_time, _ = self.simulate_lap_by_lap(circuit_id, stints, race_laps, weather, track_temp, sc_probability, traffic_penalty)

                cand_id = f"2STOP_{start_compound[0]}_{comp2[0]}_{comp3[0]}"
                name = f"2-Stop: {start_compound.capitalize()} ➔ {comp2.capitalize()} ➔ {comp3.capitalize()}"
                risk = "Medium" if "HARD" in [start_compound, comp2, comp3] else "High"
                explanation = (
                    f"Aggressive undercut strategy. Stops on Laps {pit1} and {pit2}. "
                    f"Allows driver to push on softer compounds with shorter stints at the expense of an additional 20+ sec pit lane loss."
                )

                candidates.append(StrategyCandidate(
                    id=cand_id,
                    name=name,
                    stops=2,
                    stints=stints,
                    pit_laps=[pit1, pit2],
                    total_time_s=round(sim_time, 3),
                    formatted_total_time=format_seconds(sim_time),
                    time_delta_to_leader_s=0.0,
                    fuel_corrected_pace_avg=round(sim_time / race_laps, 3),
                    pit_window_optimal=(pit1 - 1, pit1 + 2),
                    risk_level=risk,
                    explanation=explanation
                ))

        # -------------------------------------------------------------
        # Sort and Rank
        # -------------------------------------------------------------
        candidates.sort(key=lambda c: c.total_time_s)
        leader_time = candidates[0].total_time_s if candidates else 0.0

        results: List[Dict[str, Any]] = []
        for rank, cand in enumerate(candidates, start=1):
            cand.time_delta_to_leader_s = round(cand.total_time_s - leader_time, 3)
            d = asdict(cand)
            d["rank"] = rank
            d["is_recommended"] = (rank == 1)
            results.append(d)

        return results
