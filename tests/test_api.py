"""Integration tests for FastAPI REST API endpoints."""
import sys
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "services" / "model-api"))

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
