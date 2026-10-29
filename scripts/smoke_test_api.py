"""End-to-End API Smoke Test Script."""
import sys
from pathlib import Path
import json

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "services" / "model-api"))

from fastapi.testclient import TestClient
from main import app

def run_smoke_tests():
    client = TestClient(app)
    print("=== Running End-to-End Smoke Tests on Real FastAPI Instance ===")

    # 1. Health
    r = client.get("/api/health")
    assert r.status_code == 200, f"Health check failed: {r.status_code}"
    print(f"[PASS] /api/health -> {r.json()['status']}")

    # 2. Readiness
    r = client.get("/api/ready")
    assert r.status_code == 200, f"Ready check failed: {r.status_code}"
    print(f"[PASS] /api/ready -> {r.json()['status']}")

    # 3. Circuits
    r = client.get("/api/circuits")
    assert r.status_code == 200
    circuits = r.json()
    print(f"[PASS] /api/circuits -> {len(circuits)} circuits returned")

    # 4. Drivers
    r = client.get("/api/drivers")
    assert r.status_code == 200
    drivers = r.json()
    print(f"[PASS] /api/drivers -> {len(drivers)} drivers returned")

    # 5. Models Status
    r = client.get("/api/models/status")
    assert r.status_code == 200
    m_data = r.json()
    print(f"[PASS] /api/models/status -> all_ready={m_data['all_ready']} ({len(m_data['models'])} models)")

    # 6. Degradation Curve
    r = client.get("/api/models/degradation-curve?compound=MEDIUM&circuit_id=bahrain&track_temp=33.0")
    assert r.status_code == 200
    deg_data = r.json()
    print(f"[PASS] /api/models/degradation-curve -> {len(deg_data['data_points'])} data points returned")

    # 7. Live Strategy Simulation
    sim_payload = {
        "circuit_id": "bahrain",
        "total_laps": 57,
        "driver": "VER",
        "start_compound": "MEDIUM",
        "weather": "DRY",
        "track_temp": 33.0,
        "sc_probability": 0.20,
        "traffic_penalty": 0.10
    }
    r = client.post("/api/strategy/simulate", json=sim_payload)
    assert r.status_code == 200, f"Simulate failed: {r.text}"
    sim_data = r.json()
    top_strat = sim_data["strategies"][0]
    print(f"[PASS] /api/strategy/simulate -> Optimal Pit Window: Laps {sim_data['optimal_pit_window']}")
    print(f"       Top Recommendation: {top_strat['name']} (Time: {top_strat['formatted_total_time']})")

    # 8. Ingestion Status
    r = client.get("/api/ingestion/status")
    assert r.status_code == 200
    ing_data = r.json()
    print(f"[PASS] /api/ingestion/status -> {ing_data['total_events_recorded']} events recorded in manifest")

    print("\n>>> ALL SMOKE TESTS COMPLETED SUCCESSFULLY WITH ZERO ERRORS <<<")

if __name__ == "__main__":
    run_smoke_tests()
