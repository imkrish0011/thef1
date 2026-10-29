"""Unit tests for Race Simulator & Strategy Optimization Engine."""
import pytest
from ml.src.f1_strategy.simulation.engine import RaceSimulator, StintPlan

def test_fia_dry_compound_rule_enforcement():
    sim = RaceSimulator()

    # Dry race with only 1 compound used (Illegal under FIA rules)
    illegal_stints = [
        StintPlan(compound="MEDIUM", laps=25, start_lap=1, end_lap=25),
        StintPlan(compound="MEDIUM", laps=32, start_lap=26, end_lap=57)
    ]
    assert sim.validate_strategy_rules(illegal_stints, weather="DRY") is False

    # Dry race with 2 distinct slick compounds (Legal)
    legal_stints = [
        StintPlan(compound="MEDIUM", laps=25, start_lap=1, end_lap=25),
        StintPlan(compound="HARD", laps=32, start_lap=26, end_lap=57)
    ]
    assert sim.validate_strategy_rules(legal_stints, weather="DRY") is True

    # Wet race suspends the 2-slick requirement
    wet_stints = [
        StintPlan(compound="INTERMEDIATE", laps=25, start_lap=1, end_lap=25),
        StintPlan(compound="INTERMEDIATE", laps=32, start_lap=26, end_lap=57)
    ]
    assert sim.validate_strategy_rules(wet_stints, weather="LIGHT_RAIN") is True

def test_strategy_optimization_and_ranking():
    sim = RaceSimulator()
    strategies = sim.optimize_strategies(
        circuit_id="bahrain",
        total_laps=57,
        driver="VER",
        start_compound="MEDIUM",
        weather="DRY",
        track_temp=33.0
    )

    assert len(strategies) > 0
    # Top strategy must have rank 1 and is_recommended True
    assert strategies[0]["rank"] == 1
    assert strategies[0]["is_recommended"] is True
    # Strategies must be sorted in ascending order of total race time
    times = [s["total_time_s"] for s in strategies]
    assert times == sorted(times)
    # Pit window must be valid within race distance
    w = strategies[0]["pit_window_optimal"]
    assert 1 <= w[0] < w[1] <= 57
