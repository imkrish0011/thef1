"""Execution and Validation of All 5 Strategy Lab Presets against Real FastAPI Backend."""
import sys
import json
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "services" / "model-api"))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

presets = [
    {
        "name": "Bahrain Shootout",
        "key": "bahrain_shootout",
        "payload": {
            "circuit_id": "bahrain",
            "total_laps": 57,
            "driver": "VER",
            "start_compound": "SOFT",
            "weather": "DRY",
            "track_temp": 38.0,
            "sc_probability": 0.20,
            "traffic_penalty": 0.15
        }
    },
    {
        "name": "Monaco Track Position / Overcut",
        "key": "monaco_overcut",
        "payload": {
            "circuit_id": "monaco",
            "total_laps": 78,
            "driver": "LEC",
            "start_compound": "MEDIUM",
            "weather": "DRY",
            "track_temp": 28.0,
            "sc_probability": 0.55,
            "traffic_penalty": 0.35
        }
    },
    {
        "name": "Silverstone High Lateral Degradation",
        "key": "silverstone_highdeg",
        "payload": {
            "circuit_id": "silverstone",
            "total_laps": 52,
            "driver": "NOR",
            "start_compound": "MEDIUM",
            "weather": "DRY",
            "track_temp": 26.0,
            "sc_probability": 0.30,
            "traffic_penalty": 0.15
        }
    },
    {
        "name": "Spa Agility",
        "key": "spa_weather",
        "payload": {
            "circuit_id": "spa",
            "total_laps": 44,
            "driver": "VER",
            "start_compound": "MEDIUM",
            "weather": "DRY",
            "track_temp": 22.0,
            "sc_probability": 0.45,
            "traffic_penalty": 0.20
        }
    },
    {
        "name": "Safety Car Tactical Neutralization (Explicit Lap 18 Event)",
        "key": "sc_tactical",
        "payload": {
            "circuit_id": "bahrain",
            "total_laps": 57,
            "driver": "VER",
            "start_compound": "MEDIUM",
            "weather": "DRY",
            "track_temp": 34.0,
            "sc_probability": 0.70,
            "sc_start_lap": 18,
            "sc_end_lap": 22,
            "sc_duration_laps": 4,
            "sc_type": "FULL_SC"
        },
        "sc_dedicated_payload": {
            "circuit_id": "bahrain",
            "sc_lap": 18,
            "sc_duration_laps": 4,
            "scheduled_pit_lap": 25,
            "sc_type": "FULL_SC"
        }
    }
]

print("================================================================================")
print("     STRATEGY LAB PRESETS: END-TO-END EXECUTION & PAYLOAD VERIFICATION         ")
print("================================================================================")

all_passed = True
results = []

for i, p in enumerate(presets, 1):
    t0 = time.perf_counter()
    r = client.post("/api/strategy/simulate", json=p["payload"])
    latency_ms = round((time.perf_counter() - t0) * 1000, 1)

    assert r.status_code == 200, f"Preset {p['name']} failed with {r.status_code}: {r.text}"
    data = r.json()

    strategies = data.get("strategies", [])
    assert len(strategies) > 0, "No strategies returned"
    champ = strategies[0]
    window = data.get("optimal_pit_window", [0, 0])

    print(f"\n[PRESET {i}/5] {p['name']} ({p['key']})")
    print(f"  • HTTP Status:           {r.status_code} OK (Latency: {latency_ms}ms)")
    print(f"  • Input Circuit/Driver:  {data['circuit_id'].upper()} / {data['driver']} ({data['team']})")
    print(f"  • Weather/Temp:          {data['weather']} / {data['track_temp']}°C (Source: {data.get('weather_source')})")
    print(f"  • Candidates Evaluated:  {data.get('candidates_evaluated')} (Method: {data.get('search_method')})")
    print(f"  • Recommended Strategy:  {champ['name']}")
    print(f"  • Total Time:            {champ['formatted_total_time']} ({champ['total_time_s']}s)")
    print(f"  • Optimal Pit Window:    Lap {window[0]} to {window[1]}")
    print(f"  • ML Provenance:         {champ.get('model_provenance')}")
    print(f"  • Explanation:           {champ.get('explanation')[:110]}...")

    sc_dedicated_result = None
    if "sc_dedicated_payload" in p:
        r_sc = client.post("/api/strategy/safety-car", json=p["sc_dedicated_payload"])
        assert r_sc.status_code == 200
        sc_res = r_sc.json()
        print(f"  • Dedicated SC Endpoint: Lap {sc_res['safety_car_lap']} Event -> {sc_res['recommendation']} (Time saved: +{sc_res['pit_window_time_savings_s']}s)")
        sc_dedicated_result = sc_res

    results.append({
        "preset": p["name"],
        "key": p["key"],
        "status": "PASSED",
        "http_code": r.status_code,
        "latency_ms": latency_ms,
        "recommended": champ["name"],
        "time": champ["formatted_total_time"],
        "pit_window": window,
        "sc_dedicated": sc_dedicated_result
    })

print("\n================================================================================")
print(">>> ALL 5 PRESETS EXECUTED SUCCESSFULLY THROUGH REAL BACKEND SIMULATION <<<")
print("================================================================================")
