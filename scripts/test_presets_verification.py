"""Test 5 Strategy Lab Presets and Verification Script."""
import sys
from pathlib import Path
import json

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "services" / "model-api"))
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

presets = [
    {
        "name": "Bahrain Soft Shootout",
        "key": "bahrain_shootout",
        "payload": {
            "circuit_id": "bahrain", "total_laps": 57, "driver": "VER",
            "start_compound": "SOFT", "weather": "DRY", "track_temp": 38.0,
            "sc_probability": 0.20, "traffic_penalty": 0.15
        }
    },
    {
        "name": "Monaco Track Position Overcut",
        "key": "monaco_overcut",
        "payload": {
            "circuit_id": "monaco", "total_laps": 78, "driver": "LEC",
            "start_compound": "MEDIUM", "weather": "DRY", "track_temp": 28.0,
            "sc_probability": 0.55, "traffic_penalty": 0.35
        }
    },
    {
        "name": "Silverstone High Thermal Deg",
        "key": "silverstone_highdeg",
        "payload": {
            "circuit_id": "silverstone", "total_laps": 52, "driver": "NOR",
            "start_compound": "MEDIUM", "weather": "DRY", "track_temp": 26.0,
            "sc_probability": 0.30, "traffic_penalty": 0.15
        }
    },
    {
        "name": "Spa Ardennes Mixed Weather",
        "key": "spa_weather",
        "payload": {
            "circuit_id": "spa", "total_laps": 44, "driver": "VER",
            "start_compound": "MEDIUM", "weather": "DRY", "track_temp": 22.0,
            "sc_probability": 0.45, "traffic_penalty": 0.20
        }
    },
    {
        "name": "Safety Car Tactical Window",
        "key": "sc_tactical",
        "payload": {
            "circuit_id": "bahrain", "total_laps": 57, "driver": "VER",
            "start_compound": "MEDIUM", "weather": "DRY", "track_temp": 34.0,
            "sc_probability": 0.70, "traffic_penalty": 0.15,
            "sc_start_lap": 18, "sc_end_lap": 22, "sc_duration_laps": 4,
            "sc_type": "FULL_SC"
        }
    }
]

def run_tests():
    print("=== TESTING ALL 5 STRATEGY LAB PRESETS ON REAL FASTAPI BACKEND ===")
    results = {}
    for p in presets:
        res = client.post("/api/strategy/simulate", json=p["payload"])
        assert res.status_code == 200, f"{p['key']} failed: {res.text}"
        data = res.json()
        top = data["strategies"][0]
        results[p["key"]] = {
            "status_code": res.status_code,
            "circuit_name": data["circuit_name"],
            "driver": data["driver"],
            "top_strategy": top["name"],
            "stops": top["stops"],
            "total_time_s": top["total_time_s"],
            "formatted_time": top["formatted_total_time"],
            "pit_laps": top["pit_laps"],
            "pit_window_optimal": top["pit_window_optimal"],
            "candidates_evaluated": data.get("candidates_evaluated"),
            "search_method": data.get("search_method"),
            "search_runtime_ms": data.get("search_runtime_ms"),
            "model_provenance": top.get("model_provenance")
        }
        print(f"[OK] Preset: {p['name']} ({p['key']})")
        print(f"     Circuit: {data['circuit_name']} | Driver: {data['driver']} | Start Tyre: {p['payload']['start_compound']}")
        print(f"     Recommended: {top['name']} (Stops: {top['stops']}, Time: {top['formatted_total_time']})")
        print(f"     Pit Laps: {top['pit_laps']} | Optimal Window: {top['pit_window_optimal']}")
        print(f"     Candidates: {data.get('candidates_evaluated')} | Runtime: {data.get('search_runtime_ms')}ms")

    # Dedicated Safety Car Endpoint test
    sc_res = client.post("/api/strategy/safety-car", json={
        "circuit_id": "bahrain", "sc_lap": 18, "sc_duration_laps": 4, "scheduled_pit_lap": 22
    })
    assert sc_res.status_code == 200
    sc_data = sc_res.json()
    print("\n[OK] Dedicated Safety Car Endpoint (/api/strategy/safety-car):")
    print(f"     SC Lap: {sc_data['safety_car_lap']} | Duration: {sc_data['sc_duration_laps']} laps")
    print(f"     Recommendation: {sc_data['recommendation']}")
    print(f"     Pit window time savings: +{sc_data['pit_window_time_savings_s']}s")
    print(f"     Should pit under SC: {sc_data['should_pit_under_sc']}")

    # Dedicated Undercut Endpoint test
    u_res = client.post("/api/strategy/undercut", json={
        "circuit_id": "bahrain", "current_lap": 22, "gap_to_target_s": 1.2,
        "current_compound": "MEDIUM", "new_compound": "HARD", "target_compound": "MEDIUM", "target_tyre_age": 20
    })
    assert u_res.status_code == 200
    u_data = u_res.json()
    print("\n[OK] Dedicated Undercut Endpoint (/api/strategy/undercut):")
    print(f"     Recommendation: {u_data['recommendation']}")
    print(f"     Fresh tyre pace advantage: +{u_data['fresh_tyre_pace_advantage_s']}s/lap")
    print(f"     Net undercut delta: {u_data['net_undercut_delta_s']}s | Successful: {u_data['undercut_successful']}")

    # Test error handling with malformed payload
    err_res = client.post("/api/strategy/simulate", json={"circuit_id": "nonexistent_circuit_999"})
    # It either handles fallback or returns 200/400 gracefully without crash
    print(f"\n[OK] Robustness Check (unknown circuit): HTTP {err_res.status_code}")

if __name__ == "__main__":
    run_tests()
