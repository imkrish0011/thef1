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

        pit_green = self.pit_model.calculate_pit_loss(circuit_id, "GREEN")["total_pit_loss_s"]
        pit_sc = self.pit_model.calculate_pit_loss(circuit_id, "SC")["total_pit_loss_s"]
        effective_pit_loss = (1.0 - sc_probability) * pit_green + (sc_probability * pit_sc)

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
        # 2-Stop Strategies (Dynamic Window Optimization)
        # -------------------------------------------------------------
        for comp2 in compounds:
            for comp3 in compounds:
                # Check valid dry rule
                if weather.upper() == "DRY" and len(set([start_compound, comp2, comp3])) < 2:
                    continue

                best_2stop_time = float("inf")
                best_pits = [int(race_laps * 0.28), int(race_laps * 0.62)]

                # Search optimal pit laps over feasible stint ranges
                p1_candidates = [int(race_laps * 0.22), int(race_laps * 0.28), int(race_laps * 0.34)]
                for p1 in p1_candidates:
                    p2_candidates = [p1 + max(10, int(race_laps * 0.28)), p1 + max(12, int(race_laps * 0.35))]
                    for p2 in p2_candidates:
                        if p2 >= race_laps - 8:
                            continue
                        st1 = StintPlan(compound=start_compound, laps=p1, start_lap=1, end_lap=p1)
                        st2 = StintPlan(compound=comp2, laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
                        st3 = StintPlan(compound=comp3, laps=race_laps - p2, start_lap=p2 + 1, end_lap=race_laps)
                        time_2s, _ = self.simulate_lap_by_lap(circuit_id, [st1, st2, st3], race_laps, weather, track_temp, sc_probability, traffic_penalty)
                        if time_2s < best_2stop_time:
                            best_2stop_time = time_2s
                            best_pits = [p1, p2]

                stint1 = StintPlan(compound=start_compound, laps=best_pits[0], start_lap=1, end_lap=best_pits[0])
                stint2 = StintPlan(compound=comp2, laps=best_pits[1] - best_pits[0], start_lap=best_pits[0] + 1, end_lap=best_pits[1])
                stint3 = StintPlan(compound=comp3, laps=race_laps - best_pits[1], start_lap=best_pits[1] + 1, end_lap=race_laps)
                stints = [stint1, stint2, stint3]

                cand_id = f"2STOP_{start_compound[0]}_{comp2[0]}_{comp3[0]}"
                name = f"2-Stop: {start_compound.capitalize()} ➔ {comp2.capitalize()} ➔ {comp3.capitalize()}"
                risk = "Medium" if "HARD" in [start_compound, comp2, comp3] else "High"
                explanation = (
                    f"Aggressive pace strategy. Stint 1 stops Lap {best_pits[0]}, Stint 2 stops Lap {best_pits[1]}. "
                    f"Maximises tyre grip on shorter stints with high overtake potential, paying a +{effective_pit_loss:.1f}s pit penalty."
                )

                candidates.append(StrategyCandidate(
                    id=cand_id,
                    name=name,
                    stops=2,
                    stints=stints,
                    pit_laps=best_pits,
                    total_time_s=round(best_2stop_time, 3),
                    formatted_total_time=format_seconds(best_2stop_time),
                    time_delta_to_leader_s=0.0,
                    fuel_corrected_pace_avg=round(best_2stop_time / race_laps, 3),
                    pit_window_optimal=(best_pits[0] - 1, best_pits[0] + 2),
                    risk_level=risk,
                    explanation=explanation
                ))

        # -------------------------------------------------------------
        # 3-Stop Strategies (High degradation / Sprint pace)
        # -------------------------------------------------------------
        if race_laps >= 50:
            for c_mid in ["SOFT", "MEDIUM"]:
                if weather.upper() == "DRY":
                    comp_seq = [start_compound, c_mid, c_mid, "HARD" if "HARD" in compounds else "MEDIUM"]
                    if len(set(comp_seq)) < 2:
                        continue
                    p1 = max(10, int(race_laps * 0.20))
                    p2 = max(p1 + 10, int(race_laps * 0.44))
                    p3 = max(p2 + 10, int(race_laps * 0.68))

                    s1 = StintPlan(compound=comp_seq[0], laps=p1, start_lap=1, end_lap=p1)
                    s2 = StintPlan(compound=comp_seq[1], laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
                    s3 = StintPlan(compound=comp_seq[2], laps=p3 - p2, start_lap=p2 + 1, end_lap=p3)
                    s4 = StintPlan(compound=comp_seq[3], laps=race_laps - p3, start_lap=p3 + 1, end_lap=race_laps)
                    stints_3s = [s1, s2, s3, s4]

                    time_3s, _ = self.simulate_lap_by_lap(circuit_id, stints_3s, race_laps, weather, track_temp, sc_probability, traffic_penalty)
                    cand_id = f"3STOP_{comp_seq[0][0]}_{comp_seq[1][0]}_{comp_seq[2][0]}_{comp_seq[3][0]}"
                    name = f"3-Stop: {comp_seq[0].capitalize()} ➔ {comp_seq[1].capitalize()} ➔ {comp_seq[2].capitalize()} ➔ {comp_seq[3].capitalize()}"
                    candidates.append(StrategyCandidate(
                        id=cand_id,
                        name=name,
                        stops=3,
                        stints=stints_3s,
                        pit_laps=[p1, p2, p3],
                        total_time_s=round(time_3s, 3),
                        formatted_total_time=format_seconds(time_3s),
                        time_delta_to_leader_s=0.0,
                        fuel_corrected_pace_avg=round(time_3s / race_laps, 3),
                        pit_window_optimal=(p1 - 1, p1 + 2),
                        risk_level="Very High",
                        explanation=f"Extreme sprint strategy utilizing maximum grip on each stint. Requires 3 clean pit windows free of mid-pack traffic."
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

    def simulate_undercut(
        self,
        circuit_id: str,
        current_lap: int,
        gap_to_target_s: float,
        current_compound: str = "MEDIUM",
        new_compound: str = "HARD",
        target_compound: str = "MEDIUM",
        target_tyre_age: int = 22,
        track_temp: float = 33.0
    ) -> Dict[str, Any]:
        """Simulate undercut feasibility against an opponent car ahead."""
        circ = CIRCUIT_DATABASE.get(circuit_id.lower(), {})
        base_lap = circ.get("base_laptime", 90.0)

        # 1. Opponent in-lap pace on old tyre
        opp_deg = self.deg_model.predict_lap_degradation(target_compound, target_tyre_age + 1, circuit_id, track_temp)
        opp_base_delta = COMPOUND_PARAMS.get(target_compound.upper(), {}).get("base_pace_delta", 0.0)
        opp_lap_pace = base_lap + opp_base_delta + opp_deg - (0.035 * current_lap)

        # 2. Our out-lap pace on fresh tyre
        my_new_deg = self.deg_model.predict_lap_degradation(new_compound, 1, circuit_id, track_temp)
        my_new_base = COMPOUND_PARAMS.get(new_compound.upper(), {}).get("base_pace_delta", 0.0)
        my_clean_pace = base_lap + my_new_base + my_new_deg - (0.035 * current_lap)

        # Pace advantage per lap on fresh rubber vs degraded tyre
        pace_delta_s = round(opp_lap_pace - my_clean_pace, 3)

        # Net track delta: Opponent in-lap delta vs gap
        net_gain_s = round(pace_delta_s - gap_to_target_s, 2)
        success = net_gain_s > 0.0

        return {
            "circuit_id": circuit_id,
            "current_lap": current_lap,
            "gap_to_target_s": gap_to_target_s,
            "fresh_tyre_pace_advantage_s": pace_delta_s,
            "net_undercut_delta_s": net_gain_s,
            "undercut_successful": success,
            "confidence_pct": round(min(95.0, max(20.0, 50.0 + (net_gain_s * 25.0))), 1),
            "recommendation": "BOX THIS LAP TO UNDERCUT" if success else "STAY OUT - GAP TOO LARGE FOR UNDERCUT"
        }

    def simulate_sc_scenario(
        self,
        circuit_id: str,
        normal_strategy: Dict[str, Any],
        sc_lap: int,
        sc_duration_laps: int = 3
    ) -> Dict[str, Any]:
        """Simulate unexpected Safety Car deployment and compare immediate pit vs stay out."""
        circ = CIRCUIT_DATABASE.get(circuit_id.lower(), {})
        pit_green = self.pit_model.calculate_pit_loss(circuit_id, "GREEN")["total_pit_loss_s"]
        pit_sc = self.pit_model.calculate_pit_loss(circuit_id, "SC")["total_pit_loss_s"]
        time_saved = round(pit_green - pit_sc, 2)

        scheduled_pits = normal_strategy.get("pit_laps", [25])
        closest_pit = min(scheduled_pits, key=lambda p: abs(p - sc_lap)) if scheduled_pits else 25
        laps_to_pit = closest_pit - sc_lap

        should_pit = -1 <= laps_to_pit <= 14
        recommendation = "BOX NOW UNDER SAFETY CAR" if should_pit else "STAY OUT - TYRES TOO FRESH"

        return {
            "circuit_id": circuit_id,
            "safety_car_lap": sc_lap,
            "sc_duration_laps": sc_duration_laps,
            "green_flag_pit_loss_s": pit_green,
            "safety_car_pit_loss_s": pit_sc,
            "pit_window_time_savings_s": time_saved,
            "laps_to_scheduled_pit": laps_to_pit,
            "should_pit_under_sc": should_pit,
            "recommendation": recommendation,
            "net_advantage_s": time_saved if should_pit else 0.0
        }
