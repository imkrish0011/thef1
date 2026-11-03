"""Model D: Standalone F1 Race Strategy Simulation & Optimization Engine.
Simulates multi-stop candidate strategies with ML-predicted baseline pace,
Empirical Bayes tyre degradation, fuel burn, pit-loss under green/SC/VSC,
FIA tyre compound regulations, and dynamic pit window optimization.

Architecture:
RaceSimulator
├── LapTimeModel (Champion HistGradientBoostingRegressor)
├── TyreDegradationModel (Empirical Bayes + Pirelli Priors + Driver Preservation)
├── PitLossModel (Transit loss separated from stationary service)
├── RaceConditionModel (Weather, track temp, track evolution, traffic dirty-air)
└── StrategyOptimizer (Dynamic 1-stop, 2-stop, 3-stop combinatorial search)
"""
import os
import time
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Set
from dataclasses import dataclass, asdict
import numpy as np

from ml.src.f1_strategy.config import (
    MODELS_DIR,
    CIRCUIT_DATABASE,
    get_circuit_data,
    COMPOUNDS,
    SLICK_COMPOUNDS,
    MINIMUM_SLICK_COMPOUNDS_PER_DRY_RACE,
    FUEL_BURN_KG_PER_LAP,
    FUEL_PACE_PENALTY_SEC_PER_KG
)
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel, COMPOUND_PARAMS
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel
from ml.src.f1_strategy.features.builder import normalize_team_name, CANONICAL_DRIVER_TEAMS
from ml.src.f1_strategy.provenance import aggregate_provenance, component_statuses, HEURISTIC_SIMULATION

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
    is_ml_powered: bool = True
    model_provenance: str = "HistGradientBoostingRegressor"
    clean_total_time_s: Optional[float] = None
    expected_sc_discount_s: Optional[float] = None
    sc_scenario_time_s: Optional[float] = None
    search_resolution_laps: float = 1.0
    candidates_evaluated: int = 0
    search_method: str = "coarse_to_fine_lattice"
    coarse_grid_step_laps: int = 2
    local_refinement_step_laps: int = 1
    local_refinement_radius_laps: int = 2
    is_exhaustive: bool = False
    search_runtime_ms: float = 0.0
    sc_type: Optional[str] = "FULL_SC"
    provenance: str = "UNAVAILABLE"
    components_provenance: Dict[str, str] = None
    lap_records: Optional[List[Dict[str, Any]]] = None


def format_seconds(seconds: float) -> str:
    """Format seconds into HH:MM:SS.mmm or MM:SS.mmm."""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = seconds % 60
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:06.3f}"
    return f"{mins:02d}:{secs:06.3f}"


def heuristic_phase_prior(total_laps: int) -> np.ndarray:
    """Heuristic race-phase deployment prior for neutralization timing.
    
    PROVENANCE: HEURISTIC_DOMAIN_PRIOR.
    NOTE: This is NOT an empirical or learned distribution from race-control telemetry.
    Historical race-control records (track status 4/6/7) are unavailable in the current
    cleaned dataset (all raw telemetry has track_status='1').
    
    This prior encodes manually specified engineering domain assumptions:
    - Phase 1 (Laps 1-3): ~25% (standing start collisions, cold tyre accidents)
    - Phase 2 (Laps 4 to 0.25 L): ~5% (opening green stint settling)
    - Phase 3 (0.25 L to 0.65 L): ~50% (pit stop cycles, wheel-to-wheel battles, high tyre wear)
    - Phase 4 (0.65 L to L-3): ~20% (late-race fatigue, mechanical reliability failures)
    
    Normalized so sum(pdf[1:]) == 1.0.
    """
    pdf = np.zeros(total_laps + 1, dtype=float)
    if total_laps < 10:
        pdf[1:] = 1.0 / total_laps
        return pdf

    p1_end = min(3, total_laps)
    p2_end = max(p1_end + 1, int(total_laps * 0.25))
    p3_end = max(p2_end + 1, int(total_laps * 0.65))
    p4_end = max(p3_end + 1, total_laps - 3)

    pdf[1:p1_end + 1] += 0.25 / max(1, p1_end)
    if p2_end > p1_end:
        pdf[p1_end + 1:p2_end + 1] += 0.05 / max(1, p2_end - p1_end)
    if p3_end > p2_end:
        pdf[p2_end + 1:p3_end + 1] += 0.50 / max(1, p3_end - p2_end)
    if p4_end > p3_end:
        pdf[p3_end + 1:p4_end + 1] += 0.20 / max(1, p4_end - p3_end)

    total_mass = pdf[1:].sum()
    if total_mass > 0:
        pdf[1:] /= total_mass
    return pdf


def compute_sc_deployment_distribution(total_laps: int) -> np.ndarray:
    """Backward-compatible alias for heuristic_phase_prior."""
    return heuristic_phase_prior(total_laps)


class RaceConditionModel:
    """Models environmental dynamics, weather penalties, track evolution, and dirty-air traffic."""

    def get_weather_penalty(self, weather: str, compound: str) -> float:
        """Pace penalty in seconds when tyre compound is mismatched to weather."""
        w = weather.upper()
        c = compound.upper()
        if w in ("DRY", "CLEAR"):
            if c in ("INTERMEDIATE", "WET"):
                return 4.0  # Overheating wet tyres on dry asphalt
            return 0.0
        elif w in ("LIGHT_RAIN", "DAMP"):
            if c == "INTERMEDIATE":
                return 0.0
            elif c == "WET":
                return 2.0
            else:
                return 13.5  # Slicks on damp surface
        elif w in ("HEAVY_RAIN", "WET"):
            if c == "WET":
                return 0.0
            elif c == "INTERMEDIATE":
                return 3.5  # Risk of aquaplaning
            else:
                return 22.0  # Slicks in standing water
        return 0.0

    def get_traffic_dirty_air_penalty(self, traffic_penalty: float) -> float:
        """Dirty-air downforce loss when following closely in traffic (factor 0.0 to 1.0)."""
        return float(np.clip(traffic_penalty, 0.0, 1.0) * 0.70)

    def get_track_evolution_advantage(self, lap: int, total_laps: int) -> float:
        """Rubbering-in effect: track speeds up marginally as rubber is laid down."""
        frac = min(1.0, lap / max(1, total_laps))
        return -0.35 * frac  # Up to 0.35s faster towards end of race


class StrategyOptimizer:
    """Dynamic combinatorial search across 1-stop, 2-stop, and 3-stop candidate strategies.
    Strictly validates stint lengths, tyre life limits, and FIA sporting regulations.
    Ranks strategies dynamically by true minimum total race time.
    """

    def __init__(self, simulator: 'RaceSimulator'):
        self.simulator = simulator

    def validate_candidate(self, stints: List[StintPlan], total_laps: int, weather: str = "DRY") -> Tuple[bool, str]:
        """Validate candidate strategy against physical and regulatory rules:
        - Stint sum matches total race distance
        - Contiguous stint boundaries (start and end laps match)
        - Minimum stint length and maximum usable tyre life
        - Legal compounds
        - FIA dry race minimum 2 distinct slick compounds
        - No invalid or duplicated pit laps
        """
        # 1. Stint sum constraint
        sum_laps = sum(s.laps for s in stints)
        if sum_laps != total_laps:
            return False, f"Stint sum {sum_laps} does not match total race laps {total_laps}"

        # 2. Contiguous stint boundaries
        curr_lap = 1
        for i, s in enumerate(stints):
            if s.start_lap != curr_lap:
                return False, f"Stint {i+1} start lap {s.start_lap} does not match expected lap {curr_lap}"
            expected_end = curr_lap + s.laps - 1
            if s.end_lap != expected_end:
                return False, f"Stint {i+1} end lap {s.end_lap} does not match expected {expected_end}"
            curr_lap = expected_end + 1

        if curr_lap - 1 != total_laps:
            return False, f"Final stint concludes at lap {curr_lap - 1}, expected total laps {total_laps}"

        # 3. Minimum stint length (at least 4 laps per stint)
        for i, s in enumerate(stints):
            if s.laps < 4:
                return False, f"Stint {i+1} too short ({s.laps} laps, min 4)"

        # 4. Maximum usable tyre life
        for i, s in enumerate(stints):
            comp = s.compound.upper()
            max_life = self.simulator.deg_model.compound_params.get(comp, {}).get("max_usable_life", 45)
            if s.laps > max_life:
                return False, f"Stint {i+1} on {comp} ({s.laps} laps) exceeds max life ({max_life})"

        # 5. Legal compounds
        for s in stints:
            if s.compound.upper() not in COMPOUNDS:
                return False, f"Illegal compound: {s.compound}"

        # 6. FIA Dry Race Regulation: Must use at least 2 distinct slick compounds
        if weather.upper() in ("DRY", "CLEAR"):
            slicks_used = set([s.compound.upper() for s in stints if s.compound.upper() in SLICK_COMPOUNDS])
            if len(stints) > 1 and len(slicks_used) < MINIMUM_SLICK_COMPOUNDS_PER_DRY_RACE:
                return False, f"FIA Dry Regulation: Must use at least 2 distinct slick compounds, used: {slicks_used}"

        # 7. No invalid or duplicated pit laps
        pit_laps = [s.end_lap for s in stints[:-1]]
        if len(pit_laps) != len(set(pit_laps)):
            return False, f"Duplicated pit laps detected: {pit_laps}"
        for p in pit_laps:
            if p <= 1 or p >= total_laps:
                return False, f"Pit lap {p} out of valid range (1, {total_laps})"

        return True, "Valid"

    def optimize(
        self,
        circuit_id: str,
        total_laps: Optional[int] = None,
        driver: str = "VER",
        team: Optional[str] = None,
        season: int = 2024,
        reg_era: Optional[str] = None,
        start_compound: str = "MEDIUM",
        available_compounds: Optional[List[str]] = None,
        weather: str = "DRY",
        track_temp: float = 33.0,
        sc_probability: float = 0.20,
        traffic_penalty: float = 0.0,
        sc_start_lap: Optional[int] = None,
        sc_end_lap: Optional[int] = None,
        sc_duration_laps: Optional[int] = None,
        sc_type: str = "FULL_SC"
    ) -> List[Dict[str, Any]]:
        """Evaluate candidate 1-stop, 2-stop, and 3-stop strategies dynamically.
        Ranks purely by minimum simulated race time with zero hardcoded favoritism.
        Uses exhaustive 1-lap resolution for 1-stop and coarse-to-fine optimization with
        1-lap final convergence for 2-stop and 3-stop strategies.
        """
        circ = get_circuit_data(circuit_id)
        race_laps = total_laps or circ.get("total_laps", 57)
        compounds = available_compounds or (["SOFT", "MEDIUM", "HARD"] if weather.upper() in ("DRY", "CLEAR") else ["INTERMEDIATE", "WET"])

        # Normalize team, season, and regulation era
        season = season or 2024
        team = normalize_team_name(team, driver, season=season)
        if reg_era is None:
            reg_era = "active_aero_2026" if season >= 2026 else ("ground_effect_18in" if season >= 2022 else "turbo_hybrid_13in")

        candidates: List[StrategyCandidate] = []
        total_candidates_evaluated = 0
        search_res = 1.0
        t_start = time.perf_counter()

        # -------------------------------------------------------------
        # 1-Stop Strategies (Exhaustive 1-Lap Resolution)
        # -------------------------------------------------------------
        for comp2 in compounds:
            # FIA dry check
            if weather.upper() in ("DRY", "CLEAR") and comp2 == start_compound:
                continue

            max_c1 = self.simulator.deg_model.compound_params.get(start_compound.upper(), {}).get("max_usable_life", 40)
            max_c2 = self.simulator.deg_model.compound_params.get(comp2.upper(), {}).get("max_usable_life", 45)

            # Search range for pit lap
            min_pit = max(4, race_laps - max_c2)
            max_pit = min(race_laps - 4, max_c1)

            if min_pit > max_pit:
                continue

            best_1stop_time = float("inf")
            best_pit_lap = min_pit
            best_meta = {}

            # Full 1-lap resolution
            for pit_lap in range(min_pit, max_pit + 1, 1):
                stint1 = StintPlan(compound=start_compound, laps=pit_lap, start_lap=1, end_lap=pit_lap)
                stint2 = StintPlan(compound=comp2, laps=race_laps - pit_lap, start_lap=pit_lap + 1, end_lap=race_laps)
                stints = [stint1, stint2]

                valid, _ = self.validate_candidate(stints, race_laps, weather)
                if not valid:
                    continue

                total_candidates_evaluated += 1
                sim_time, records, meta = self.simulator.simulate_lap_by_lap(
                    circuit_id=circuit_id,
                    stints=stints,
                    total_laps=race_laps,
                    driver=driver,
                    team=team,
                    season=season,
                    reg_era=reg_era,
                    weather=weather,
                    track_temp=track_temp,
                    sc_probability=sc_probability,
                    traffic_penalty=traffic_penalty,
                    sc_start_lap=sc_start_lap,
                    sc_end_lap=sc_end_lap,
                    sc_duration_laps=sc_duration_laps,
                    sc_type=sc_type
                )
                if sim_time < best_1stop_time:
                    best_1stop_time = sim_time
                    best_pit_lap = pit_lap
                    best_meta = meta
                    best_meta["lap_records"] = records

            if best_1stop_time < float("inf"):
                stint1 = StintPlan(compound=start_compound, laps=best_pit_lap, start_lap=1, end_lap=best_pit_lap)
                stint2 = StintPlan(compound=comp2, laps=race_laps - best_pit_lap, start_lap=best_pit_lap + 1, end_lap=race_laps)
                window = (max(1, best_pit_lap - 2), min(race_laps - 5, best_pit_lap + 2))
                cand_id = f"1STOP_{start_compound[0]}_{comp2[0]}"
                name = f"1-Stop: {start_compound.capitalize()} -> {comp2.capitalize()}"
                risk = "Low" if comp2 == "HARD" else "Medium"
                explanation = (
                    f"Controlled tyre management strategy with {driver} ({team}). Pit window opens Lap {window[0]} to {window[1]}. "
                    f"Minimises pit transit penalty while maintaining tyre stability on {comp2}."
                )

                candidates.append(StrategyCandidate(
                    id=cand_id,
                    name=name,
                    stops=1,
                    stints=[stint1, stint2],
                    pit_laps=[best_pit_lap],
                    total_time_s=round(best_1stop_time, 3),
                    formatted_total_time=format_seconds(best_1stop_time),
                    time_delta_to_leader_s=0.0,
                    fuel_corrected_pace_avg=round(best_1stop_time / race_laps, 3),
                    pit_window_optimal=window,
                    risk_level=risk,
                    explanation=explanation,
                    is_ml_powered=best_meta.get("is_ml_prediction", True),
                    model_provenance=best_meta.get("model_provenance", "HistGradientBoostingRegressor"),
                    clean_total_time_s=round(best_meta.get("clean_race_time_s", best_1stop_time), 3),
                    expected_sc_discount_s=round(best_meta.get("expected_sc_discount_s", 0.0), 2),
                    sc_scenario_time_s=round(best_meta.get("sc_scenario_time_s", best_1stop_time), 3),
                    search_resolution_laps=search_res,
                    candidates_evaluated=total_candidates_evaluated,
                    search_method="exhaustive_grid",
                    coarse_grid_step_laps=1,
                    local_refinement_step_laps=1,
                    local_refinement_radius_laps=0,
                    is_exhaustive=True,
                    search_runtime_ms=0.0,
                    sc_type=sc_type,
                    provenance=best_meta.get("provenance", "UNAVAILABLE"),
                    components_provenance=best_meta.get("components_provenance", {}),
                    lap_records=best_meta.get("lap_records")
                ))

        # -------------------------------------------------------------
        # 2-Stop Strategies (Coarse-to-Fine Optimization with 1-Lap Refinement)
        # -------------------------------------------------------------
        for comp2 in compounds:
            for comp3 in compounds:
                # Check valid dry rule
                if weather.upper() in ("DRY", "CLEAR") and len(set([start_compound, comp2, comp3])) < 2:
                    continue

                max_c1 = self.simulator.deg_model.compound_params.get(start_compound.upper(), {}).get("max_usable_life", 40)
                max_c2 = self.simulator.deg_model.compound_params.get(comp2.upper(), {}).get("max_usable_life", 45)
                max_c3 = self.simulator.deg_model.compound_params.get(comp3.upper(), {}).get("max_usable_life", 45)

                min_p1 = max(4, race_laps - max_c2 - max_c3)
                max_p1 = min(max_c1, race_laps - 8)
                if min_p1 > max_p1:
                    continue

                best_2stop_time = float("inf")
                best_pits = [min_p1, min_p1 + 15]
                best_meta_2s = {}

                # Coarse grid: step = 2 laps
                for p1 in range(min_p1, max_p1 + 1, 2):
                    min_p2 = p1 + max(4, race_laps - p1 - max_c3)
                    max_p2 = min(p1 + max_c2, race_laps - 4)
                    if min_p2 > max_p2:
                        continue

                    for p2 in range(min_p2, max_p2 + 1, 2):
                        st1 = StintPlan(compound=start_compound, laps=p1, start_lap=1, end_lap=p1)
                        st2 = StintPlan(compound=comp2, laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
                        st3 = StintPlan(compound=comp3, laps=race_laps - p2, start_lap=p2 + 1, end_lap=race_laps)

                        valid, _ = self.validate_candidate([st1, st2, st3], race_laps, weather)
                        if not valid:
                            continue

                        total_candidates_evaluated += 1
                        time_2s, records, meta = self.simulator.simulate_lap_by_lap(
                            circuit_id=circuit_id,
                            stints=[st1, st2, st3],
                            total_laps=race_laps,
                            driver=driver,
                            team=team,
                            season=season,
                            reg_era=reg_era,
                            weather=weather,
                            track_temp=track_temp,
                            sc_probability=sc_probability,
                            traffic_penalty=traffic_penalty,
                            sc_start_lap=sc_start_lap,
                            sc_end_lap=sc_end_lap,
                                 sc_duration_laps=sc_duration_laps,
                                 sc_type=sc_type
                        )
                        if time_2s < best_2stop_time:
                            best_2stop_time = time_2s
                            best_pits = [p1, p2]
                            best_meta_2s = meta
                            best_meta_2s["lap_records"] = records

                # Fine local refinement: 1-lap resolution in +/- 2 laps around best_pits
                if best_2stop_time < float("inf"):
                    ref_p1_min = max(min_p1, best_pits[0] - 2)
                    ref_p1_max = min(max_p1, best_pits[0] + 2)
                    for p1 in range(ref_p1_min, ref_p1_max + 1, 1):
                        min_p2 = p1 + max(4, race_laps - p1 - max_c3)
                        max_p2 = min(p1 + max_c2, race_laps - 4)
                        ref_p2_min = max(min_p2, best_pits[1] - 2)
                        ref_p2_max = min(max_p2, best_pits[1] + 2)
                        for p2 in range(ref_p2_min, ref_p2_max + 1, 1):
                            if [p1, p2] == best_pits:
                                continue
                            st1 = StintPlan(compound=start_compound, laps=p1, start_lap=1, end_lap=p1)
                            st2 = StintPlan(compound=comp2, laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
                            st3 = StintPlan(compound=comp3, laps=race_laps - p2, start_lap=p2 + 1, end_lap=race_laps)
                            valid, _ = self.validate_candidate([st1, st2, st3], race_laps, weather)
                            if not valid:
                                continue
                            total_candidates_evaluated += 1
                            time_2s, records, meta = self.simulator.simulate_lap_by_lap(
                                circuit_id=circuit_id,
                                stints=[st1, st2, st3],
                                total_laps=race_laps,
                                driver=driver,
                                team=team,
                                season=season,
                                reg_era=reg_era,
                                weather=weather,
                                track_temp=track_temp,
                                sc_probability=sc_probability,
                                traffic_penalty=traffic_penalty,
                                sc_start_lap=sc_start_lap,
                                sc_end_lap=sc_end_lap,
                                 sc_duration_laps=sc_duration_laps,
                                 sc_type=sc_type
                            )
                            if time_2s < best_2stop_time:
                                best_2stop_time = time_2s
                                best_pits = [p1, p2]
                                best_meta_2s = meta
                                best_meta_2s["lap_records"] = records

                    st1 = StintPlan(compound=start_compound, laps=best_pits[0], start_lap=1, end_lap=best_pits[0])
                    st2 = StintPlan(compound=comp2, laps=best_pits[1] - best_pits[0], start_lap=best_pits[0] + 1, end_lap=best_pits[1])
                    st3 = StintPlan(compound=comp3, laps=race_laps - best_pits[1], start_lap=best_pits[1] + 1, end_lap=race_laps)

                    cand_id = f"2STOP_{start_compound[0]}_{comp2[0]}_{comp3[0]}"
                    name = f"2-Stop: {start_compound.capitalize()} -> {comp2.capitalize()} -> {comp3.capitalize()}"
                    risk = "Medium" if "HARD" in [start_compound, comp2, comp3] else "High"
                    explanation = (
                        f"Aggressive pace strategy with {driver} ({team}). Stint 1 stops Lap {best_pits[0]}, Stint 2 stops Lap {best_pits[1]}. "
                        f"Maximises tyre grip on shorter stints with high overtake potential."
                    )

                    candidates.append(StrategyCandidate(
                        id=cand_id,
                        name=name,
                        stops=2,
                        stints=[st1, st2, st3],
                        pit_laps=best_pits,
                        total_time_s=round(best_2stop_time, 3),
                        formatted_total_time=format_seconds(best_2stop_time),
                        time_delta_to_leader_s=0.0,
                        fuel_corrected_pace_avg=round(best_2stop_time / race_laps, 3),
                        pit_window_optimal=(best_pits[0] - 1, best_pits[0] + 2),
                        risk_level=risk,
                        explanation=explanation,
                        is_ml_powered=best_meta_2s.get("is_ml_prediction", True),
                        model_provenance=best_meta_2s.get("model_provenance", "HistGradientBoostingRegressor"),
                        clean_total_time_s=round(best_meta_2s.get("clean_race_time_s", best_2stop_time), 3),
                        expected_sc_discount_s=round(best_meta_2s.get("expected_sc_discount_s", 0.0), 2),
                        sc_scenario_time_s=round(best_meta_2s.get("sc_scenario_time_s", best_2stop_time), 3),
                        search_resolution_laps=search_res,
                        candidates_evaluated=total_candidates_evaluated,
                        search_method="coarse_to_fine_lattice",
                        coarse_grid_step_laps=2,
                        local_refinement_step_laps=1,
                        local_refinement_radius_laps=2,
                        is_exhaustive=False,
                         search_runtime_ms=0.0,
                         sc_type=sc_type,
                         provenance=best_meta_2s.get("provenance", "UNAVAILABLE"),
                         components_provenance=best_meta_2s.get("components_provenance", {}),
                         lap_records=best_meta_2s.get("lap_records")
                    ))

        # -------------------------------------------------------------
        # 3-Stop Strategies (Full Combinatorial Legal Sequence Enumeration + Coarse-to-Fine 1-Lap Refinement)
        # -------------------------------------------------------------
        if race_laps >= 44:
            potential_sequences = []
            if weather.upper() in ("DRY", "CLEAR"):
                base_slicks = [c for c in compounds if c in SLICK_COMPOUNDS]
                for c2 in base_slicks:
                    for c3 in base_slicks:
                        for c4 in base_slicks:
                            seq = [start_compound, c2, c3, c4]
                            if len(set(seq)) >= 2:
                                potential_sequences.append(seq)
            else:
                for c2 in compounds:
                    for c3 in compounds:
                        for c4 in compounds:
                            potential_sequences.append([start_compound, c2, c3, c4])

            # Deduplicate compound sequences
            seen_seqs = set()
            unique_sequences = []
            for s in potential_sequences:
                t = tuple(s)
                if t not in seen_seqs:
                    seen_seqs.add(t)
                    unique_sequences.append(s)

            # Evaluate EVERY valid sequence - zero arbitrary truncation!
            for comp_seq in unique_sequences:
                # Bounded stint lengths from degradation model: 4 <= stint <= min(max_usable_life, 40% race distance)
                max_c1 = min(self.simulator.deg_model.compound_params.get(comp_seq[0].upper(), {}).get("max_usable_life", 35), int(0.40 * race_laps))
                max_c2 = min(self.simulator.deg_model.compound_params.get(comp_seq[1].upper(), {}).get("max_usable_life", 35), int(0.40 * race_laps))
                max_c3 = min(self.simulator.deg_model.compound_params.get(comp_seq[2].upper(), {}).get("max_usable_life", 35), int(0.40 * race_laps))
                max_c4 = min(self.simulator.deg_model.compound_params.get(comp_seq[3].upper(), {}).get("max_usable_life", 35), int(0.40 * race_laps))

                min_p1 = max(4, race_laps - max_c2 - max_c3 - max_c4)
                max_p1 = min(max_c1, race_laps - 12)
                if min_p1 > max_p1:
                    continue

                best_3stop_time = float("inf")
                best_3s_pits = [min_p1, min_p1 + 10, min_p1 + 20]
                best_meta_3s = {}

                # Coarse grid: step = 4 laps
                for p1 in range(min_p1, max_p1 + 1, 4):
                    min_p2 = p1 + max(4, race_laps - p1 - max_c3 - max_c4)
                    max_p2 = min(p1 + max_c2, race_laps - 8)
                    if min_p2 > max_p2:
                        continue
                    for p2 in range(min_p2, max_p2 + 1, 4):
                        min_p3 = p2 + max(4, race_laps - p2 - max_c4)
                        max_p3 = min(p2 + max_c3, race_laps - 4)
                        if min_p3 > max_p3:
                            continue
                        for p3 in range(min_p3, max_p3 + 1, 4):
                            s1 = StintPlan(compound=comp_seq[0], laps=p1, start_lap=1, end_lap=p1)
                            s2 = StintPlan(compound=comp_seq[1], laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
                            s3 = StintPlan(compound=comp_seq[2], laps=p3 - p2, start_lap=p2 + 1, end_lap=p3)
                            s4 = StintPlan(compound=comp_seq[3], laps=race_laps - p3, start_lap=p3 + 1, end_lap=race_laps)
                            stints_3s = [s1, s2, s3, s4]

                            valid, _ = self.validate_candidate(stints_3s, race_laps, weather)
                            if not valid:
                                continue

                            total_candidates_evaluated += 1
                            time_3s, records_3s, meta_3s = self.simulator.simulate_lap_by_lap(
                                circuit_id=circuit_id,
                                stints=stints_3s,
                                total_laps=race_laps,
                                driver=driver,
                                team=team,
                                season=season,
                                reg_era=reg_era,
                                weather=weather,
                                track_temp=track_temp,
                                sc_probability=sc_probability,
                                traffic_penalty=traffic_penalty,
                                sc_start_lap=sc_start_lap,
                                sc_end_lap=sc_end_lap,
                                sc_duration_laps=sc_duration_laps,
                                sc_type=sc_type
                            )
                            if time_3s < best_3stop_time:
                                best_3stop_time = time_3s
                                best_3s_pits = [p1, p2, p3]
                                best_meta_3s = meta_3s
                                best_meta_3s["lap_records"] = records_3s

                # Fine local refinement: 1-lap resolution around best_3s_pits (+/- 1 lap)
                if best_3stop_time < float("inf"):
                    ref_p1_min = max(min_p1, best_3s_pits[0] - 1)
                    ref_p1_max = min(max_p1, best_3s_pits[0] + 1)
                    for p1 in range(ref_p1_min, ref_p1_max + 1, 1):
                        min_p2 = p1 + max(4, race_laps - p1 - max_c3 - max_c4)
                        max_p2 = min(p1 + max_c2, race_laps - 8)
                        ref_p2_min = max(min_p2, best_3s_pits[1] - 1)
                        ref_p2_max = min(max_p2, best_3s_pits[1] + 1)
                        for p2 in range(ref_p2_min, ref_p2_max + 1, 1):
                            min_p3 = p2 + max(4, race_laps - p2 - max_c4)
                            max_p3 = min(p2 + max_c3, race_laps - 4)
                            ref_p3_min = max(min_p3, best_3s_pits[2] - 1)
                            ref_p3_max = min(max_p3, best_3s_pits[2] + 1)
                            for p3 in range(ref_p3_min, ref_p3_max + 1, 1):
                                if [p1, p2, p3] == best_3s_pits:
                                    continue
                                s1 = StintPlan(compound=comp_seq[0], laps=p1, start_lap=1, end_lap=p1)
                                s2 = StintPlan(compound=comp_seq[1], laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
                                s3 = StintPlan(compound=comp_seq[2], laps=p3 - p2, start_lap=p2 + 1, end_lap=p3)
                                s4 = StintPlan(compound=comp_seq[3], laps=race_laps - p3, start_lap=p3 + 1, end_lap=race_laps)
                                stints_3s = [s1, s2, s3, s4]
                                valid, _ = self.validate_candidate(stints_3s, race_laps, weather)
                                if not valid:
                                    continue
                                total_candidates_evaluated += 1
                                time_3s, records_3s, meta_3s = self.simulator.simulate_lap_by_lap(
                                    circuit_id=circuit_id,
                                    stints=stints_3s,
                                    total_laps=race_laps,
                                    driver=driver,
                                    team=team,
                                    season=season,
                                    reg_era=reg_era,
                                    weather=weather,
                                    track_temp=track_temp,
                                    sc_probability=sc_probability,
                                    traffic_penalty=traffic_penalty,
                                    sc_start_lap=sc_start_lap,
                                    sc_end_lap=sc_end_lap,
                                    sc_duration_laps=sc_duration_laps,
                                    sc_type=sc_type
                                )
                                if time_3s < best_3stop_time:
                                    best_3stop_time = time_3s
                                    best_3s_pits = [p1, p2, p3]
                                    best_meta_3s = meta_3s
                                    best_meta_3s["lap_records"] = records_3s

                    s1 = StintPlan(compound=comp_seq[0], laps=best_3s_pits[0], start_lap=1, end_lap=best_3s_pits[0])
                    s2 = StintPlan(compound=comp_seq[1], laps=best_3s_pits[1] - best_3s_pits[0], start_lap=best_3s_pits[0] + 1, end_lap=best_3s_pits[1])
                    s3 = StintPlan(compound=comp_seq[2], laps=best_3s_pits[2] - best_3s_pits[1], start_lap=best_3s_pits[1] + 1, end_lap=best_3s_pits[2])
                    s4 = StintPlan(compound=comp_seq[3], laps=race_laps - best_3s_pits[2], start_lap=best_3s_pits[2] + 1, end_lap=race_laps)

                    cand_id = f"3STOP_{comp_seq[0][0]}_{comp_seq[1][0]}_{comp_seq[2][0]}_{comp_seq[3][0]}"
                    name = f"3-Stop: {comp_seq[0].capitalize()} -> {comp_seq[1].capitalize()} -> {comp_seq[2].capitalize()} -> {comp_seq[3].capitalize()}"
                    candidates.append(StrategyCandidate(
                        id=cand_id,
                        name=name,
                        stops=3,
                        stints=[s1, s2, s3, s4],
                        pit_laps=best_3s_pits,
                        total_time_s=round(best_3stop_time, 3),
                        formatted_total_time=format_seconds(best_3stop_time),
                        time_delta_to_leader_s=0.0,
                        fuel_corrected_pace_avg=round(best_3stop_time / race_laps, 3),
                        pit_window_optimal=(best_3s_pits[0] - 1, best_3s_pits[0] + 2),
                        risk_level="Very High",
                        explanation=f"Extreme sprint strategy utilizing maximum grip on each stint with {driver} ({team}).",
                        is_ml_powered=best_meta_3s.get("is_ml_prediction", True),
                        model_provenance=best_meta_3s.get("model_provenance", "HistGradientBoostingRegressor"),
                        clean_total_time_s=round(best_meta_3s.get("clean_race_time_s", best_3stop_time), 3),
                        expected_sc_discount_s=round(best_meta_3s.get("expected_sc_discount_s", 0.0), 2),
                        sc_scenario_time_s=round(best_meta_3s.get("sc_scenario_time_s", best_3stop_time), 3),
                        search_resolution_laps=search_res,
                        candidates_evaluated=total_candidates_evaluated,
                        search_method="coarse_to_fine_lattice",
                        coarse_grid_step_laps=4,
                        local_refinement_step_laps=1,
                        local_refinement_radius_laps=1,
                        is_exhaustive=False,
                         search_runtime_ms=0.0,
                         sc_type=sc_type,
                         provenance=best_meta_3s.get("provenance", "UNAVAILABLE"),
                         components_provenance=best_meta_3s.get("components_provenance", {}),
                         lap_records=best_meta_3s.get("lap_records")
                    ))

        # -------------------------------------------------------------
        # Deduplicate Candidates and Sort Strictly by Total Time
        # -------------------------------------------------------------
        total_runtime_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
        dedup_candidates: Dict[str, StrategyCandidate] = {}
        for cand in candidates:
            if cand.id not in dedup_candidates or cand.total_time_s < dedup_candidates[cand.id].total_time_s:
                cand.candidates_evaluated = total_candidates_evaluated
                cand.search_resolution_laps = search_res
                cand.search_runtime_ms = total_runtime_ms
                dedup_candidates[cand.id] = cand

        candidates = list(dedup_candidates.values())
        candidates.sort(key=lambda c: c.total_time_s)
        leader_time = candidates[0].total_time_s if candidates else 0.0

        results: List[Dict[str, Any]] = []
        for rank, cand in enumerate(candidates, start=1):
            cand.time_delta_to_leader_s = round(cand.total_time_s - leader_time, 3)
            if rank == 1 and len(candidates) > 1:
                runner_up = candidates[1]
                delta_gap = round(runner_up.total_time_s - cand.total_time_s, 2)
                pit_loss_val = round(self.simulator.pit_model.get_effective_pit_loss(circuit_id, sc_probability), 1)
                if cand.stops < runner_up.stops:
                    cand.explanation += f" Recommended: Saves {delta_gap}s over {runner_up.name} by eliminating an extra ~{pit_loss_val}s pit stop penalty while preserving viable tyre pace."
                elif cand.stops > runner_up.stops:
                    cand.explanation += f" Recommended: Outpaces {runner_up.name} by {delta_gap}s due to higher average tyre grip and fresher rubber across shorter stints overcoming the additional ~{pit_loss_val}s pit transit loss."
                else:
                    cand.explanation += f" Recommended: Edges out {runner_up.name} by {delta_gap}s through superior compound degradation balance and stint length optimization."
            d = asdict(cand)
            d["rank"] = rank
            d["is_recommended"] = (rank == 1)
            results.append(d)

        return results


class RaceSimulator:
    """Integrated F1 Race Simulation Engine.
    Consumes ML LapTimeModel, Empirical Bayes TyreDegradationModel, PitLossModel,
    RaceConditionModel, and StrategyOptimizer.
    """

    def __init__(
        self,
        model_dir: Path = MODELS_DIR,
        lap_time_model: Optional[LapTimeModel] = None,
        deg_model: Optional[TyreDegradationModel] = None,
        pit_model: Optional[PitLossModel] = None
    ):
        self.model_dir = model_dir
        self.lap_time_model = lap_time_model or LapTimeModel(model_dir=self.model_dir)
        self.deg_model = deg_model or TyreDegradationModel(model_dir=self.model_dir)
        self.pit_model = pit_model or PitLossModel(model_dir=self.model_dir)
        self.condition_model = RaceConditionModel()
        self.optimizer = StrategyOptimizer(self)
        self._pace_cache: Dict[Tuple, Any] = {}

    def simulate_lap_by_lap(
        self,
        circuit_id: str,
        stints: List[StintPlan],
        total_laps: int,
        driver: str = "VER",
        team: Optional[str] = None,
        season: int = 2024,
        reg_era: Optional[str] = None,
        weather: str = "DRY",
        track_temp: float = 33.0,
        sc_probability: float = 0.20,
        traffic_penalty: float = 0.0,
        sc_start_lap: Optional[int] = None,
        sc_end_lap: Optional[int] = None,
        sc_duration_laps: Optional[int] = None,
        sc_type: str = "FULL_SC"
    ) -> Tuple[float, List[Dict[str, Any]], Dict[str, Any]]:
        """Simulate race lap-by-lap across planned stints and return total race time,
        lap telemetry records, and model provenance metadata.

        SCIENTIFIC SEPARATION (ZERO DOUBLE-COUNTING):
        1. Baseline pace: LapTimeModel predicts driver/circuit/compound baseline pace on fresh tyres (tyre_life=1).
        2. Tyre degradation: TyreDegradationModel provides the wear progression over stint tyre_age (linear + non-linear cliff).
           Degradation is NEVER added twice.
        3. Fuel burn: Weight burn (~1.75 kg/lap) reduces car mass, improving pace by ~0.033s per lap.
        4. Pit loss: PitLossModel separates transit loss from stationary service duration.
           Base pit stops use green-flag pit loss. SC pit loss applies strictly when pit stop occurs within active SC window.
        """
        circ = get_circuit_data(circuit_id)
        fallback_base = circ.get("base_laptime", 90.0)

        # Normalize team, season, and regulation era
        season = season or 2024
        team = normalize_team_name(team, driver, season=season)
        if reg_era is None:
            reg_era = "active_aero_2026" if season >= 2026 else ("ground_effect_18in" if season >= 2022 else "turbo_hybrid_13in")

        # Precompute pit loss under Green, SC, and VSC
        pit_green_info = self.pit_model.calculate_pit_loss(circuit_id, "GREEN")
        pit_sc_info = self.pit_model.calculate_pit_loss(circuit_id, "SC")
        pit_vsc_info = self.pit_model.calculate_pit_loss(circuit_id, "VSC")
        pit_green = pit_green_info["total_pit_loss_s"]
        pit_sc = pit_sc_info["total_pit_loss_s"]
        pit_vsc = pit_vsc_info["total_pit_loss_s"]

        is_vsc = (str(sc_type).upper() in ("VSC", "VIRTUAL_SAFETY_CAR"))
        pit_neutral = pit_vsc if is_vsc else pit_sc
        neutral_info = pit_vsc_info if is_vsc else pit_sc_info
        neutral_cond = "VSC" if is_vsc else "SC"
        sc_type_norm = "VSC" if is_vsc else "FULL_SC"
        delta_neutral = max(0.0, pit_green - pit_neutral)

        raw_total_time = 0.0
        clean_total_time = 0.0
        lap_records: List[Dict[str, Any]] = []
        current_lap = 1
        is_ml_used = False
        provenance = "PHYSICS_FALLBACK_ONLY"
        components_provenance = component_statuses(
            lap_ml=bool(self.lap_time_model and self.lap_time_model.is_fitted),
            degradation_empirical=bool(getattr(self.deg_model, "is_fitted", False)),
            pit_empirical=bool(getattr(self.pit_model, "metadata", {})),
        )

        for stint_idx, stint in enumerate(stints):
            compound = stint.compound.upper()

            # 1. Obtain baseline pace on fresh tyres (tyre_life=1) for this driver/circuit/compound
            rainfall_val = 1 if weather.upper() in ("LIGHT_RAIN", "HEAVY_RAIN") else 0
            cache_key = (
                circuit_id.lower(),
                driver.upper(),
                (team or "").upper(),
                season,
                (reg_era or ""),
                compound.upper(),
                round(track_temp, 1),
                rainfall_val
            )

            if cache_key in self._pace_cache:
                base_pace, is_ml_used, provenance = self._pace_cache[cache_key]
            elif self.lap_time_model.is_fitted:
                try:
                    pred_res = self.lap_time_model.predict_lap(
                        circuit_id=circuit_id,
                        driver=driver,
                        team=team,
                        season=season,
                        reg_era=reg_era,
                        compound=compound,
                        lap_number=1,
                        tyre_life=1,
                        stint=stint_idx + 1,
                        track_temp=track_temp,
                        rainfall=rainfall_val,
                        total_laps=total_laps
                    )
                    base_pace = pred_res["predicted_lap_time_s"]
                    is_ml_used = pred_res.get("is_ml_prediction", True)
                    provenance = pred_res.get("model_provenance", "HistGradientBoostingRegressor")
                    self._pace_cache[cache_key] = (base_pace, is_ml_used, provenance)
                except Exception as e:
                    logger.warning(f"LapTimeModel inference failed: {e}; using physics base.")
                    comp_delta = COMPOUND_PARAMS.get(compound, {}).get("base_pace_delta", 0.0)
                    base_pace = fallback_base + comp_delta
                    is_ml_used = False
                    provenance = "PHYSICS_FALLBACK_ON_ERROR"
                    components_provenance["lap_time_model"] = HEURISTIC_SIMULATION
            else:
                comp_delta = COMPOUND_PARAMS.get(compound, {}).get("base_pace_delta", 0.0)
                base_pace = fallback_base + comp_delta
                is_ml_used = False
                provenance = "PHYSICS_FALLBACK_NOT_FITTED"
                components_provenance["lap_time_model"] = HEURISTIC_SIMULATION

            for stint_lap in range(1, stint.laps + 1):
                tyre_age = stint.tyre_age_start + stint_lap - 1

                # 2. Tyre degradation delta from fresh tyre baseline
                deg_loss = self.deg_model.predict_lap_degradation(
                    compound=compound,
                    tyre_age=tyre_age,
                    circuit_id=circuit_id,
                    track_temp=track_temp,
                    driver=driver
                )

                # 3. Fuel mass burn: Car gets ~0.033s faster each lap as fuel burns down
                fuel_advantage = -0.033 * (current_lap - 1)

                # 4. Weather penalty
                weather_penalty = self.condition_model.get_weather_penalty(weather, compound)

                # 5. Out-lap cold tyre warmup penalty (first lap of new stint after pit stop)
                warmup_penalty = 1.2 if (stint_lap == 1 and stint_idx > 0) else 0.0

                # 6. Traffic dirty air loss
                traffic_loss = self.condition_model.get_traffic_dirty_air_penalty(traffic_penalty)

                # 7. Track rubbering-in evolution
                track_evolution = self.condition_model.get_track_evolution_advantage(current_lap, total_laps)

                # Net lap time
                lap_time = base_pace + deg_loss + fuel_advantage + weather_penalty + warmup_penalty + traffic_loss + track_evolution

                # Pit stop check at end of stint (except final stint)
                is_pit_lap = (stint_lap == stint.laps and stint_idx < len(stints) - 1)
                dur = sc_duration_laps if sc_duration_laps is not None else (2 if is_vsc else 4)
                if is_pit_lap:
                    # Check if pit stop falls within explicit active Safety Car period
                    sc_active = False
                    if sc_start_lap is not None:
                        sc_end = sc_end_lap if sc_end_lap is not None else (sc_start_lap + dur - 1)
                        sc_active = (sc_start_lap <= current_lap <= sc_end)

                    if sc_active:
                        pit_time = pit_neutral
                        applied_pit_info = neutral_info
                        pit_condition = neutral_cond
                    else:
                        pit_time = pit_green
                        applied_pit_info = pit_green_info
                        pit_condition = "GREEN"
                else:
                    pit_time = 0.0
                    applied_pit_info = pit_green_info
                    pit_condition = "NONE"

                raw_total_time += (lap_time + pit_time)
                clean_total_time += (lap_time + (pit_green if is_pit_lap else 0.0))

                lap_records.append({
                    "lap": current_lap,
                    "stint": stint_idx + 1,
                    "compound": compound,
                    "tyre_age": tyre_age,
                    "lap_time_s": round(lap_time, 3),
                    "base_pace_s": round(base_pace, 3),
                    "deg_loss_s": round(deg_loss, 3),
                    "fuel_delta_s": round(fuel_advantage, 3),
                    "is_pit_stop": is_pit_lap,
                    "pit_condition": pit_condition,
                    "pit_time_s": round(pit_time, 2),
                    "stationary_time_s": round(applied_pit_info["stationary_time_s"], 2) if is_pit_lap else 0.0,
                    "transit_loss_s": round(applied_pit_info["transit_loss_s"], 2) if is_pit_lap else 0.0,
                    "provenance": aggregate_provenance(components_provenance),
                    "components_provenance": components_provenance.copy()
                })

                current_lap += 1

        # Collect planned pit laps
        planned_pit_laps = []
        cum_lap = 0
        for st in stints[:-1]:
            cum_lap += st.laps
            planned_pit_laps.append(cum_lap)

        stops_count = len(planned_pit_laps)
        dur = sc_duration_laps if sc_duration_laps is not None else (2 if is_vsc else 4)

        # Explicit vs Probabilistic Safety Car Calculation
        if sc_start_lap is not None:
            # Deterministic: Stop within [sc_start, sc_end] received pit_neutral; all others received pit_green
            total_time = raw_total_time
            expected_sc_discount = round(clean_total_time - raw_total_time, 2)
            sc_scenario_time = raw_total_time
            sc_calc_mode = "deterministic_window"
            overlap_prob = 1.0 if any(sc_start_lap <= p <= (sc_end_lap or (sc_start_lap + dur - 1)) for p in planned_pit_laps) else 0.0
        elif sc_probability > 0.0 and stops_count > 0:
            # Probabilistic scenario expectation using heuristic race-phase deployment prior
            sc_pdf = heuristic_phase_prior(total_laps)
            # Take the union of lap indices across all pit windows to prevent double counting
            covered_laps = set()
            for pit_lap in planned_pit_laps:
                win_start = max(1, pit_lap - dur + 1)
                win_end = min(total_laps, pit_lap)
                for l in range(win_start, win_end + 1):
                    covered_laps.add(l)

            overlap_prob = float(sc_pdf[list(covered_laps)].sum()) if covered_laps else 0.0
            overlap_prob = min(1.0, max(0.0, overlap_prob))

            # Single neutralization event can save pit loss at AT MOST ONE pit stop
            expected_sc_discount = round(sc_probability * overlap_prob * delta_neutral, 2)
            total_time = round(clean_total_time - expected_sc_discount, 3)
            # In the scenario where a neutralization event occurs during a pit stop, 1 stop gains the discount
            sc_scenario_time = round(clean_total_time - delta_neutral, 3)
            sc_calc_mode = "probabilistic_scenario_expectation"
        else:
            expected_sc_discount = 0.0
            total_time = clean_total_time
            sc_scenario_time = clean_total_time
            sc_calc_mode = "no_safety_car"
            overlap_prob = 0.0

        meta = {
            "is_ml_prediction": is_ml_used,
            "model_provenance": provenance,
            "provenance": aggregate_provenance(components_provenance),
            "components_provenance": components_provenance,
            "circuit_id": circuit_id,
            "driver": driver,
            "team": team,
            "season": season,
            "reg_era": reg_era,
            "total_laps_simulated": len(lap_records),
            "clean_race_time_s": round(clean_total_time, 3),
            "expected_race_time_s": round(total_time, 3),
            "expected_sc_discount_s": round(expected_sc_discount, 2),
            "sc_scenario_time_s": round(sc_scenario_time, 3),
            "sc_probability": sc_probability,
            "sc_duration_laps": dur,
            "sc_type": sc_type_norm,
            "sc_model": "heuristic_phase_prior",
            "sc_model_provenance": "HEURISTIC_DOMAIN_PRIOR",
            "sc_overlap_probability": round(overlap_prob, 4),
            "pit_saving_per_stop_s": round(delta_neutral, 2),
            "pit_loss_green_s": round(pit_green, 2),
            "pit_loss_sc_s": round(pit_sc, 2),
            "pit_loss_vsc_s": round(pit_vsc, 2),
            "sc_calculation_mode": sc_calc_mode,
            "sc_deployment_distribution": "heuristic_phase_prior",
            "blanket_sc_discount_eliminated": True
        }

        return total_time, lap_records, meta

    def validate_strategy_rules(self, stints: List[StintPlan], weather: str = "DRY", total_laps: int = 57) -> bool:
        """Enforce FIA regulations via StrategyOptimizer."""
        valid, _ = self.optimizer.validate_candidate(stints, total_laps, weather)
        return valid

    def optimize_strategies(
        self,
        circuit_id: str,
        total_laps: Optional[int] = None,
        driver: str = "VER",
        team: Optional[str] = None,
        season: int = 2024,
        reg_era: Optional[str] = None,
        start_compound: str = "MEDIUM",
        available_compounds: Optional[List[str]] = None,
        weather: str = "DRY",
        track_temp: float = 33.0,
        sc_probability: float = 0.20,
        traffic_penalty: float = 0.0,
        sc_start_lap: Optional[int] = None,
        sc_end_lap: Optional[int] = None,
        sc_duration_laps: Optional[int] = None,
        sc_type: str = "FULL_SC"
    ) -> List[Dict[str, Any]]:
        """Delegate strategy optimization to StrategyOptimizer."""
        return self.optimizer.optimize(
            circuit_id=circuit_id,
            total_laps=total_laps,
            driver=driver,
            team=team,
            season=season,
            reg_era=reg_era,
            start_compound=start_compound,
            available_compounds=available_compounds,
            weather=weather,
            track_temp=track_temp,
            sc_probability=sc_probability,
            traffic_penalty=traffic_penalty,
            sc_start_lap=sc_start_lap,
            sc_end_lap=sc_end_lap,
            sc_duration_laps=sc_duration_laps,
            sc_type=sc_type
        )

    # Backward-compatible singular alias
    optimize_strategy = optimize_strategies

    def simulate_undercut(
        self,
        circuit_id: str,
        current_lap: int,
        gap_to_target_s: float,
        current_compound: str = "MEDIUM",
        new_compound: str = "HARD",
        target_compound: str = "MEDIUM",
        target_tyre_age: int = 22,
        track_temp: float = 33.0,
        driver: str = "VER",
        target_driver: str = "HAM"
    ) -> Dict[str, Any]:
        """Simulate undercut feasibility using genuine ML-predicted baseline and degradation rates."""
        # 1. Opponent in-lap pace on old tyre
        if self.lap_time_model.is_fitted:
            p_opp = self.lap_time_model.predict_lap(circuit_id, driver=target_driver, compound=target_compound, tyre_life=1)
            opp_base = p_opp["predicted_lap_time_s"]
            is_ml = True
        else:
            circ = get_circuit_data(circuit_id)
            opp_base = circ.get("base_laptime", 90.0) + COMPOUND_PARAMS.get(target_compound.upper(), {}).get("base_pace_delta", 0.0)
            is_ml = False

        opp_deg = self.deg_model.predict_lap_degradation(target_compound, target_tyre_age + 1, circuit_id, track_temp, driver=target_driver)
        opp_lap_pace = opp_base + opp_deg - (0.033 * current_lap)

        # 2. Our out-lap pace on fresh tyre
        if self.lap_time_model.is_fitted:
            p_my = self.lap_time_model.predict_lap(circuit_id, driver=driver, compound=new_compound, tyre_life=1)
            my_base = p_my["predicted_lap_time_s"]
        else:
            circ = get_circuit_data(circuit_id)
            my_base = circ.get("base_laptime", 90.0) + COMPOUND_PARAMS.get(new_compound.upper(), {}).get("base_pace_delta", 0.0)

        my_deg = self.deg_model.predict_lap_degradation(new_compound, 1, circuit_id, track_temp, driver=driver)
        # Flying lap pace advantage of fresh rubber over degraded tyre
        fresh_tyre_pace_advantage = round((opp_base + opp_deg) - (my_base + my_deg), 3)

        # Out-lap pace with tyre warmup (+0.6s on out-lap)
        my_outlap_pace = my_base + my_deg - (0.033 * current_lap) + 0.6

        # Net track delta on the undercut lap
        net_gain_s = round(opp_lap_pace - my_outlap_pace - gap_to_target_s, 2)
        success = net_gain_s > 0.0

        return {
            "circuit_id": circuit_id,
            "current_lap": current_lap,
            "gap_to_target_s": gap_to_target_s,
            "fresh_tyre_pace_advantage_s": fresh_tyre_pace_advantage,
            "net_undercut_delta_s": net_gain_s,
            "undercut_successful": success,
            "confidence_pct": None,
            "confidence_available": False,
            "confidence_method": "UNAVAILABLE_NO_CALIBRATED_UNDERCUT_OUTCOME_MODEL",
            "scenario_range_s": None,
            "recommendation": "BOX THIS LAP TO UNDERCUT" if success else "STAY OUT - GAP TOO LARGE FOR UNDERCUT",
            "is_ml_prediction": is_ml,
            "driver": driver,
            "target_driver": target_driver
        }

    def simulate_sc_scenario(
        self,
        circuit_id: str,
        normal_strategy: Dict[str, Any],
        sc_lap: int,
        sc_duration_laps: int = 3,
        sc_type: str = "FULL_SC"
    ) -> Dict[str, Any]:
        """Simulate unexpected Safety Car deployment and compare immediate pit vs stay out."""
        is_vsc = (str(sc_type).upper() in ("VSC", "VIRTUAL_SAFETY_CAR"))
        cond_str = "VSC" if is_vsc else "SC"
        pit_green = self.pit_model.calculate_pit_loss(circuit_id, "GREEN")["total_pit_loss_s"]
        pit_neutral = self.pit_model.calculate_pit_loss(circuit_id, cond_str)["total_pit_loss_s"]
        time_saved = round(pit_green - pit_neutral, 2)

        scheduled_pits = normal_strategy.get("pit_laps", [25])
        closest_pit = min(scheduled_pits, key=lambda p: abs(p - sc_lap)) if scheduled_pits else 25
        laps_to_pit = closest_pit - sc_lap

        should_pit = -1 <= laps_to_pit <= 14
        recommendation = f"BOX NOW UNDER {cond_str}" if should_pit else "STAY OUT - TYRES TOO FRESH"

        return {
            "circuit_id": circuit_id,
            "safety_car_lap": sc_lap,
            "sc_duration_laps": sc_duration_laps,
            "sc_type": cond_str,
            "sc_model_provenance": "HEURISTIC_DOMAIN_PRIOR",
            "green_flag_pit_loss_s": pit_green,
            "safety_car_pit_loss_s": pit_neutral,
            "pit_window_time_savings_s": time_saved,
            "laps_to_scheduled_pit": laps_to_pit,
            "should_pit_under_sc": should_pit,
            "recommendation": recommendation,
            "net_advantage_s": time_saved if should_pit else 0.0
        }
