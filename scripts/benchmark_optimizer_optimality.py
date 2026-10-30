"""Benchmark Optimizer Search Optimality Gap: Coarse-to-Fine Lattice vs Exhaustive 1-Lap Search.
Validates search accuracy, measures optimality gap, and quantifies runtime speedup.
"""
import sys
import time
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.simulation.engine import RaceSimulator, StintPlan, StrategyCandidate, format_seconds
from ml.src.f1_strategy.config import CIRCUIT_DATABASE, MODELS_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def run_exhaustive_2stop_search(
    simulator: RaceSimulator,
    circuit_id: str,
    total_laps: int,
    start_compound: str,
    comp2: str,
    comp3: str,
    driver: str = "VER",
    season: int = 2024
) -> Dict[str, Any]:
    """Pure brute-force exhaustive 1-lap grid search across every single valid integer pit pair (p1, p2)."""
    t0 = time.perf_counter()
    best_time = float("inf")
    best_pits = [0, 0]
    evaluated = 0

    max_c1 = simulator.deg_model.compound_params.get(start_compound.upper(), {}).get("max_usable_life", 35)
    max_c2 = simulator.deg_model.compound_params.get(comp2.upper(), {}).get("max_usable_life", 35)
    max_c3 = simulator.deg_model.compound_params.get(comp3.upper(), {}).get("max_usable_life", 35)

    p1_min = max(4, total_laps - max_c2 - max_c3)
    p1_max = min(total_laps - 8, max_c1)

    for p1 in range(p1_min, p1_max + 1, 1):
        p2_min = max(p1 + 4, total_laps - max_c3)
        p2_max = min(total_laps - 4, p1 + max_c2)
        for p2 in range(p2_min, p2_max + 1, 1):
            st1 = StintPlan(compound=start_compound, laps=p1, start_lap=1, end_lap=p1)
            st2 = StintPlan(compound=comp2, laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
            st3 = StintPlan(compound=comp3, laps=total_laps - p2, start_lap=p2 + 1, end_lap=total_laps)
            stints = [st1, st2, st3]

            valid, _ = simulator.optimizer.validate_candidate(stints, total_laps, "DRY")
            if not valid:
                continue

            evaluated += 1
            sim_time, _, _ = simulator.simulate_lap_by_lap(
                circuit_id=circuit_id,
                stints=stints,
                total_laps=total_laps,
                driver=driver,
                season=season,
                sc_probability=0.0
            )
            if sim_time < best_time:
                best_time = sim_time
                best_pits = [p1, p2]

    runtime_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "best_time_s": round(best_time, 3),
        "best_pit_laps": best_pits,
        "candidates_evaluated": evaluated,
        "runtime_ms": runtime_ms
    }


def run_coarse_to_fine_2stop_search(
    simulator: RaceSimulator,
    circuit_id: str,
    total_laps: int,
    start_compound: str,
    comp2: str,
    comp3: str,
    driver: str = "VER",
    season: int = 2024
) -> Dict[str, Any]:
    """Coarse lattice exploration (step 2) with local refinement (radius 2, step 1)."""
    t0 = time.perf_counter()
    best_coarse_time = float("inf")
    best_coarse_pits = [0, 0]
    evaluated = 0

    max_c1 = simulator.deg_model.compound_params.get(start_compound.upper(), {}).get("max_usable_life", 35)
    max_c2 = simulator.deg_model.compound_params.get(comp2.upper(), {}).get("max_usable_life", 35)
    max_c3 = simulator.deg_model.compound_params.get(comp3.upper(), {}).get("max_usable_life", 35)

    p1_min = max(4, total_laps - max_c2 - max_c3)
    p1_max = min(total_laps - 8, max_c1)

    # Coarse step 2
    for p1 in range(p1_min, p1_max + 1, 2):
        p2_min = max(p1 + 4, total_laps - max_c3)
        p2_max = min(total_laps - 4, p1 + max_c2)
        for p2 in range(p2_min, p2_max + 1, 2):
            st1 = StintPlan(compound=start_compound, laps=p1, start_lap=1, end_lap=p1)
            st2 = StintPlan(compound=comp2, laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
            st3 = StintPlan(compound=comp3, laps=total_laps - p2, start_lap=p2 + 1, end_lap=total_laps)
            stints = [st1, st2, st3]

            valid, _ = simulator.optimizer.validate_candidate(stints, total_laps, "DRY")
            if not valid:
                continue

            evaluated += 1
            sim_time, _, _ = simulator.simulate_lap_by_lap(
                circuit_id=circuit_id,
                stints=stints,
                total_laps=total_laps,
                driver=driver,
                season=season,
                sc_probability=0.0
            )
            if sim_time < best_coarse_time:
                best_coarse_time = sim_time
                best_coarse_pits = [p1, p2]

    # Fine refinement radius 2, step 1
    best_refined_time = best_coarse_time
    best_refined_pits = list(best_coarse_pits)
    r1_start = max(p1_min, best_coarse_pits[0] - 2)
    r1_end = min(p1_max, best_coarse_pits[0] + 2)

    for p1 in range(r1_start, r1_end + 1, 1):
        r2_start = max(p1 + 4, best_coarse_pits[1] - 2)
        r2_end = min(total_laps - 4, best_coarse_pits[1] + 2)
        for p2 in range(r2_start, r2_end + 1, 1):
            if [p1, p2] == best_coarse_pits:
                continue
            st1 = StintPlan(compound=start_compound, laps=p1, start_lap=1, end_lap=p1)
            st2 = StintPlan(compound=comp2, laps=p2 - p1, start_lap=p1 + 1, end_lap=p2)
            st3 = StintPlan(compound=comp3, laps=total_laps - p2, start_lap=p2 + 1, end_lap=total_laps)
            stints = [st1, st2, st3]

            valid, _ = simulator.optimizer.validate_candidate(stints, total_laps, "DRY")
            if not valid:
                continue

            evaluated += 1
            sim_time, _, _ = simulator.simulate_lap_by_lap(
                circuit_id=circuit_id,
                stints=stints,
                total_laps=total_laps,
                driver=driver,
                season=season,
                sc_probability=0.0
            )
            if sim_time < best_refined_time:
                best_refined_time = sim_time
                best_refined_pits = [p1, p2]

    runtime_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "best_time_s": round(best_refined_time, 3),
        "best_pit_laps": best_refined_pits,
        "coarse_pit_laps": best_coarse_pits,
        "candidates_evaluated": evaluated,
        "runtime_ms": runtime_ms
    }


def main():
    logger.info("Initiating Optimizer Search Optimality Benchmark...")
    simulator = RaceSimulator()

    test_cases = [
        {
            "name": "Bahrain GP (57 Laps) — High Deg, 2-Stop (Soft -> Hard -> Hard)",
            "circuit_id": "bahrain",
            "total_laps": 57,
            "start_compound": "SOFT",
            "comp2": "HARD",
            "comp3": "HARD",
            "driver": "VER"
        },
        {
            "name": "Monza Italian GP (53 Laps) — Low Deg, 2-Stop (Medium -> Hard -> Soft)",
            "circuit_id": "monza",
            "total_laps": 53,
            "start_compound": "MEDIUM",
            "comp2": "HARD",
            "comp3": "SOFT",
            "driver": "HAM"
        },
        {
            "name": "Silverstone British GP (52 Laps) — Medium-High Deg, 2-Stop (Medium -> Hard -> Hard)",
            "circuit_id": "silverstone",
            "total_laps": 52,
            "start_compound": "MEDIUM",
            "comp2": "HARD",
            "comp3": "HARD",
            "driver": "NOR"
        }
    ]

    benchmark_results = []
    total_gap_s = 0.0

    for tc in test_cases:
        logger.info(f"Running benchmark for: {tc['name']}...")
        exh = run_exhaustive_2stop_search(
            simulator, tc["circuit_id"], tc["total_laps"],
            tc["start_compound"], tc["comp2"], tc["comp3"], tc["driver"]
        )
        c2f = run_coarse_to_fine_2stop_search(
            simulator, tc["circuit_id"], tc["total_laps"],
            tc["start_compound"], tc["comp2"], tc["comp3"], tc["driver"]
        )

        optimality_gap_s = round(c2f["best_time_s"] - exh["best_time_s"], 4)
        total_gap_s += abs(optimality_gap_s)
        pit_lap_drift_laps = max(abs(c2f["best_pit_laps"][0] - exh["best_pit_laps"][0]),
                                 abs(c2f["best_pit_laps"][1] - exh["best_pit_laps"][1]))
        speedup = round(exh["runtime_ms"] / max(0.1, c2f["runtime_ms"]), 2)

        benchmark_results.append({
            "test_case": tc["name"],
            "circuit_id": tc["circuit_id"],
            "total_laps": tc["total_laps"],
            "exhaustive": exh,
            "coarse_to_fine": c2f,
            "optimality_gap_s": optimality_gap_s,
            "pit_window_drift_laps": pit_lap_drift_laps,
            "speedup_ratio": speedup,
            "is_globally_optimal": optimality_gap_s == 0.0
        })
        logger.info(f"  Gap: {optimality_gap_s:.4f}s | Pit Drift: {pit_lap_drift_laps} laps | Speedup: {speedup}x")

    summary = {
        "benchmark_name": "Coarse-to-Fine Lattice vs 1-Lap Exhaustive Grid Benchmark",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "test_cases_count": len(benchmark_results),
        "mean_optimality_gap_s": round(total_gap_s / len(benchmark_results), 4),
        "max_optimality_gap_s": round(max(r["optimality_gap_s"] for r in benchmark_results), 4),
        "global_optimum_hit_rate_pct": round(sum(1 for r in benchmark_results if r["is_globally_optimal"]) / len(benchmark_results) * 100.0, 1),
        "search_method_details": {
            "coarse_grid_step_laps": 2,
            "local_refinement_step_laps": 1,
            "local_refinement_radius_laps": 2,
            "provenance": "COARSE_TO_FINE_LATTICE_WITH_LOCAL_REFINEMENT"
        },
        "results": benchmark_results
    }

    out_file = ROOT_DIR / "data" / "models" / "optimizer_optimality_benchmark.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    services_out = ROOT_DIR / "services" / "model-api" / "data" / "models" / "optimizer_optimality_benchmark.json"
    if services_out.parent.exists():
        with open(services_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
    logger.info(f"Benchmark summary saved to {out_file} and {services_out}")
    return summary


if __name__ == "__main__":
    main()
