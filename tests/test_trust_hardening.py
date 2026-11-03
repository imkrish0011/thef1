"""Regression tests for calibrated uncertainty, provenance, and integrity APIs."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "services" / "model-api"))

from fastapi.testclient import TestClient

from ml.src.f1_strategy.models.calibration import load_calibration
from ml.src.f1_strategy.simulation.engine import RaceSimulator, StintPlan
from main import app


def test_calibration_artifact_is_residual_based_and_assessed():
    artifact = load_calibration(ROOT_DIR / "data" / "models" / "lap_time_calibration.json")
    assert artifact is not None
    q = artifact["global_quantiles"]
    assert q["q10_residual_s"] <= q["q50_residual_s"] <= q["q90_residual_s"]
    assert artifact["assessment"]["overall"]["sample_count"] > 0
    assert "coverage_pct" in artifact["assessment"]["overall"]


def test_prediction_interval_is_calibrated_or_explicitly_unavailable():
    client = TestClient(app)
    response = client.post(
        "/api/predict/lap",
        json={"circuit_id": "bahrain", "driver": "VER", "compound": "MEDIUM", "lap_number": 10, "tyre_life": 5},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["calibration_status"] in {"CALIBRATED_RESIDUAL_QUANTILES", "UNAVAILABLE"}
    if data["calibration_status"] == "CALIBRATED_RESIDUAL_QUANTILES":
        assert data["p10_lap_time_s"] <= data["p50_lap_time_s"] <= data["p90_lap_time_s"]


def test_undercut_does_not_expose_arbitrary_probability():
    client = TestClient(app)
    response = client.post(
        "/api/strategy/undercut",
        json={"circuit_id": "bahrain", "gap_to_target_s": 1.0, "target_tyre_age": 20},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["confidence_pct"] is None
    assert data["confidence_available"] is False


def test_simulated_laps_have_component_provenance_and_reconcile():
    simulator = RaceSimulator()
    stints = [
        StintPlan("MEDIUM", 25, 1, 25),
        StintPlan("HARD", 32, 26, 57),
    ]
    total, records, metadata = simulator.simulate_lap_by_lap("bahrain", stints, 57, driver="VER")
    assert len(records) == 57
    recorded_total = sum(record["lap_time_s"] + record["pit_time_s"] for record in records)
    assert abs(recorded_total - metadata["clean_race_time_s"]) < 0.02
    assert metadata["expected_race_time_s"] == round(total, 3)
    assert metadata["provenance"] == "MIXED"
    assert all(record["provenance"] == "MIXED" for record in records)
