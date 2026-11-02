"""Integration tests for FastAPI REST API endpoints."""
import sys
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "services" / "model-api"))
sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_health_and_readiness(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    res = client.get("/api/ready")
    assert res.status_code == 200
    assert "storage" in res.json()

def test_data_quality_uses_verified_manifest(client):
    res = client.get("/api/data/quality")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "VERIFIED"
    assert data["manifest_verified"] is True
    assert data["provenance"] == "AUTHENTIC_HISTORICAL_DATA"
    assert data["sample_counts"]["total_clean_green_laps"] > 0

def test_circuits_and_drivers(client):
    res = client.get("/api/circuits")
    assert res.status_code == 200
    circuits = res.json()
    assert len(circuits) >= 15
    assert any(c["id"] == "bahrain" for c in circuits)

    res = client.get("/api/drivers")
    assert res.status_code == 200
    drivers = res.json()
    assert any(d["code"] == "VER" for d in drivers)

def test_strategy_simulation_endpoint(client):
    payload = {
        "circuit_id": "bahrain",
        "total_laps": 57,
        "driver": "VER",
        "start_compound": "MEDIUM",
        "weather": "DRY",
        "track_temp": 33.0,
        "sc_probability": 0.20,
        "traffic_penalty": 0.0
    }
    res = client.post("/api/strategy/simulate", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["circuit_id"] == "bahrain"
    assert len(data["strategies"]) > 0
    assert data["strategies"][0]["rank"] == 1
    assert "optimal_pit_window" in data

def test_degradation_curve_endpoint(client):
    res = client.get("/api/models/degradation-curve?compound=SOFT&circuit_id=bahrain&track_temp=35.0")
    assert res.status_code == 200
    data = res.json()
    assert data["compound"] == "SOFT"
    assert len(data["data_points"]) > 20

def test_evaluation_endpoints(client):
    res_m = client.get("/api/evaluation/metrics")
    assert res_m.status_code == 200
    data_m = res_m.json()
    assert data_m["future_data_leakage_prevented"] is True
    assert "lap_time_prediction" in data_m
    assert "strategy_backtest_alignment" in data_m

    res_r = client.get("/api/evaluation/residuals")
    assert res_r.status_code == 200
    assert len(res_r.json()) >= 5

    res_b = client.get("/api/evaluation/backtest")
    assert res_b.status_code == 200
    assert len(res_b.json()) >= 5
    assert any(b["winner"] == "VER" for b in res_b.json())

def test_undercut_endpoint(client):
    payload = {
        "circuit_id": "bahrain",
        "current_lap": 22,
        "gap_to_target_s": 0.9,
        "current_compound": "MEDIUM",
        "new_compound": "HARD",
        "target_compound": "MEDIUM",
        "target_tyre_age": 22
    }
    res = client.post("/api/strategy/undercut", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "undercut_successful" in data
    assert "confidence_pct" in data

def test_safety_car_endpoint(client):
    payload = {
        "circuit_id": "bahrain",
        "sc_lap": 20,
        "sc_duration_laps": 3,
        "scheduled_pit_lap": 24
    }
    res = client.post("/api/strategy/safety-car", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["should_pit_under_sc"] is True
    assert data["pit_window_time_savings_s"] > 5.0
