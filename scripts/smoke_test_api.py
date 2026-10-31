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

    # 9. Model Evaluation Metrics
    r = client.get("/api/evaluation/metrics")
    assert r.status_code == 200
    eval_data = r.json()
    print(f"[PASS] /api/evaluation/metrics -> Target Leakage Audit: {eval_data['target_leakage_audit']}")
    ltp = eval_data["lap_time_prediction"]
    val = ltp.get("validation_2024", {})
    test = ltp.get("held_out_test_2025", {})
    print(f"       Lap Time MAE: 2024 Val {val.get('mae_s')}s (R²: {val.get('r2_score')}); "
          f"2025 Test {test.get('mae_s')}s (R²: {test.get('r2_score')})")

    # 10. Evaluation Residuals & Backtest
    r = client.get("/api/evaluation/residuals")
    assert r.status_code == 200
    print(f"[PASS] /api/evaluation/residuals -> {len(r.json())} error distribution bins")

    r = client.get("/api/evaluation/backtest")
    assert r.status_code == 200
    print(f"[PASS] /api/evaluation/backtest -> {len(r.json())} held-out races backtested")

    # 11. Undercut & Safety Car Simulations
    r = client.post("/api/strategy/undercut", json={
        "circuit_id": "bahrain", "current_lap": 22, "gap_to_target_s": 0.9,
        "current_compound": "MEDIUM", "new_compound": "HARD", "target_compound": "MEDIUM", "target_tyre_age": 22
    })
    assert r.status_code == 200
    u_data = r.json()
    print(f"[PASS] /api/strategy/undercut -> Result: {u_data['recommendation']} ({u_data['confidence_pct']}%)")

    r = client.post("/api/strategy/safety-car", json={
        "circuit_id": "bahrain", "sc_lap": 21, "sc_duration_laps": 3, "scheduled_pit_lap": 24
    })
    assert r.status_code == 200
    sc_data = r.json()
    print(f"[PASS] /api/strategy/safety-car -> Result: {sc_data['recommendation']} (Time saved: +{sc_data['pit_window_time_savings_s']}s)")

    # 12. Lap Prediction & QuickML endpoints
    r = client.post("/api/predict/lap", json={
        "circuit_id": "bahrain", "driver": "VER", "compound": "MEDIUM", "lap_number": 1, "tyre_life": 1, "stint": 1
    })
    assert r.status_code == 200, f"Lap predict failed: {r.text}"
    p_data = r.json()
    print(f"[PASS] /api/predict/lap -> Predicted Lap Time: {p_data['predicted_lap_time_s']}s (ML Powered: {p_data['is_ml_prediction']})")

    r = client.post("/api/predict/quickml", json={
        "circuit_id": "bahrain", "driver": "VER", "compound": "MEDIUM", "lap_number": 20, "tyre_life": 10
    })
    assert r.status_code == 200, f"QuickML failed: {r.text}"
    q_data = r.json()
    print(f"[PASS] /api/predict/quickml -> Predicted Lap Time: {q_data['predicted_lap_time_s']}s ({q_data['formatted_lap_time']})")

    print("\n>>> ALL SMOKE TESTS COMPLETED SUCCESSFULLY WITH ZERO ERRORS <<<")

if __name__ == "__main__":
    run_smoke_tests()
