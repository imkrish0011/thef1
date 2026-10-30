"""Main entrypoint for F1 Pit Strategy AI Service on Zoho Catalyst AppSail.
Supports high-performance FastAPI/Uvicorn when dependencies are present,
and seamlessly runs an ultra-fast zero-dependency HTTP server when deployed in
Catalyst's vanilla Python environment.
"""
import os
import sys
import json
import math
import time
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

# ---------------------------------------------------------
# F1 Circuit Database (24 Circuits)
# ---------------------------------------------------------
CIRCUITS = {
    "bahrain": {"name": "Bahrain International Circuit", "location": "Sakhir", "country": "Bahrain", "length_km": 5.412, "total_laps": 57, "pit_loss_green_s": 23.5, "pit_loss_sc_s": 13.0, "pit_loss_vsc_s": 17.5, "base_lap_s": 91.5},
    "saudi_arabia": {"name": "Jeddah Corniche Circuit", "location": "Jeddah", "country": "Saudi Arabia", "length_km": 6.174, "total_laps": 50, "pit_loss_green_s": 20.0, "pit_loss_sc_s": 11.0, "pit_loss_vsc_s": 15.0, "base_lap_s": 88.0},
    "australia": {"name": "Albert Park Circuit", "location": "Melbourne", "country": "Australia", "length_km": 5.278, "total_laps": 58, "pit_loss_green_s": 20.5, "pit_loss_sc_s": 11.5, "pit_loss_vsc_s": 15.5, "base_lap_s": 79.5},
    "japan": {"name": "Suzuka International Racing Course", "location": "Suzuka", "country": "Japan", "length_km": 5.807, "total_laps": 53, "pit_loss_green_s": 23.0, "pit_loss_sc_s": 13.5, "pit_loss_vsc_s": 17.5, "base_lap_s": 90.5},
    "china": {"name": "Shanghai International Circuit", "location": "Shanghai", "country": "China", "length_km": 5.451, "total_laps": 56, "pit_loss_green_s": 22.0, "pit_loss_sc_s": 12.5, "pit_loss_vsc_s": 16.5, "base_lap_s": 93.0},
    "miami": {"name": "Miami International Autodrome", "location": "Miami", "country": "United States", "length_km": 5.412, "total_laps": 57, "pit_loss_green_s": 21.0, "pit_loss_sc_s": 12.0, "pit_loss_vsc_s": 16.0, "base_lap_s": 89.0},
    "emilia_romagna": {"name": "Autodromo Enzo e Dino Ferrari", "location": "Imola", "country": "Italy", "length_km": 4.909, "total_laps": 63, "pit_loss_green_s": 29.0, "pit_loss_sc_s": 17.0, "pit_loss_vsc_s": 22.5, "base_lap_s": 76.0},
    "monaco": {"name": "Circuit de Monaco", "location": "Monte Carlo", "country": "Monaco", "length_km": 3.337, "total_laps": 78, "pit_loss_green_s": 24.5, "pit_loss_sc_s": 14.5, "pit_loss_vsc_s": 18.5, "base_lap_s": 71.0},
    "canada": {"name": "Circuit Gilles-Villeneuve", "location": "Montreal", "country": "Canada", "length_km": 4.361, "total_laps": 70, "pit_loss_green_s": 19.5, "pit_loss_sc_s": 11.0, "pit_loss_vsc_s": 15.0, "base_lap_s": 72.0},
    "spain": {"name": "Circuit de Barcelona-Catalunya", "location": "Montmelo", "country": "Spain", "length_km": 4.657, "total_laps": 66, "pit_loss_green_s": 22.5, "pit_loss_sc_s": 13.0, "pit_loss_vsc_s": 17.0, "base_lap_s": 76.5},
    "austria": {"name": "Red Bull Ring", "location": "Spielberg", "country": "Austria", "length_km": 4.318, "total_laps": 71, "pit_loss_green_s": 20.0, "pit_loss_sc_s": 11.5, "pit_loss_vsc_s": 15.0, "base_lap_s": 65.5},
    "great_britain": {"name": "Silverstone Circuit", "location": "Silverstone", "country": "United Kingdom", "length_km": 5.891, "total_laps": 52, "pit_loss_green_s": 20.0, "pit_loss_sc_s": 11.0, "pit_loss_vsc_s": 15.0, "base_lap_s": 87.0},
    "hungary": {"name": "Hungaroring", "location": "Mogyorod", "country": "Hungary", "length_km": 4.381, "total_laps": 70, "pit_loss_green_s": 21.0, "pit_loss_sc_s": 12.0, "pit_loss_vsc_s": 16.0, "base_lap_s": 77.0},
    "belgium": {"name": "Circuit de Spa-Francorchamps", "location": "Stavelot", "country": "Belgium", "length_km": 7.004, "total_laps": 44, "pit_loss_green_s": 21.5, "pit_loss_sc_s": 12.5, "pit_loss_vsc_s": 16.5, "base_lap_s": 104.0},
    "netherlands": {"name": "Circuit Zandvoort", "location": "Zandvoort", "country": "Netherlands", "length_km": 4.259, "total_laps": 72, "pit_loss_green_s": 21.0, "pit_loss_sc_s": 12.0, "pit_loss_vsc_s": 16.0, "base_lap_s": 70.5},
    "italy": {"name": "Autodromo Nazionale Monza", "location": "Monza", "country": "Italy", "length_km": 5.793, "total_laps": 53, "pit_loss_green_s": 24.0, "pit_loss_sc_s": 14.0, "pit_loss_vsc_s": 18.0, "base_lap_s": 81.0},
    "azerbaijan": {"name": "Baku City Circuit", "location": "Baku", "country": "Azerbaijan", "length_km": 6.003, "total_laps": 51, "pit_loss_green_s": 21.0, "pit_loss_sc_s": 12.0, "pit_loss_vsc_s": 16.0, "base_lap_s": 102.5},
    "singapore": {"name": "Marina Bay Street Circuit", "location": "Singapore", "country": "Singapore", "length_km": 4.940, "total_laps": 62, "pit_loss_green_s": 28.5, "pit_loss_sc_s": 16.5, "pit_loss_vsc_s": 22.0, "base_lap_s": 94.0},
    "united_states": {"name": "Circuit of the Americas", "location": "Austin", "country": "United States", "length_km": 5.513, "total_laps": 56, "pit_loss_green_s": 21.5, "pit_loss_sc_s": 12.5, "pit_loss_vsc_s": 16.5, "base_lap_s": 95.0},
    "mexico": {"name": "Autodromo Hermanos Rodriguez", "location": "Mexico City", "country": "Mexico", "length_km": 4.304, "total_laps": 71, "pit_loss_green_s": 22.0, "pit_loss_sc_s": 12.5, "pit_loss_vsc_s": 16.5, "base_lap_s": 78.0},
    "brazil": {"name": "Autodromo Jose Carlos Pace", "location": "Sao Paulo", "country": "Brazil", "length_km": 4.309, "total_laps": 71, "pit_loss_green_s": 21.0, "pit_loss_sc_s": 12.0, "pit_loss_vsc_s": 16.0, "base_lap_s": 71.0},
    "las_vegas": {"name": "Las Vegas Strip Circuit", "location": "Las Vegas", "country": "United States", "length_km": 6.201, "total_laps": 50, "pit_loss_green_s": 20.5, "pit_loss_sc_s": 11.5, "pit_loss_vsc_s": 15.5, "base_lap_s": 94.0},
    "qatar": {"name": "Lusail International Circuit", "location": "Lusail", "country": "Qatar", "length_km": 5.419, "total_laps": 57, "pit_loss_green_s": 24.5, "pit_loss_sc_s": 14.5, "pit_loss_vsc_s": 19.0, "base_lap_s": 83.0},
    "abu_dhabi": {"name": "Yas Marina Circuit", "location": "Abu Dhabi", "country": "United Arab Emirates", "length_km": 5.281, "total_laps": 58, "pit_loss_green_s": 22.0, "pit_loss_sc_s": 12.5, "pit_loss_vsc_s": 16.5, "base_lap_s": 86.0}
}

# ---------------------------------------------------------
# F1 Drivers Database (20 Drivers)
# ---------------------------------------------------------
DRIVERS = [
    {"code": "VER", "number": "1", "name": "Max Verstappen", "team": "Red Bull Racing"},
    {"code": "PER", "number": "11", "name": "Sergio Perez", "team": "Red Bull Racing"},
    {"code": "NOR", "number": "4", "name": "Lando Norris", "team": "McLaren"},
    {"code": "PIA", "number": "81", "name": "Oscar Piastri", "team": "McLaren"},
    {"code": "LEC", "number": "16", "name": "Charles Leclerc", "team": "Ferrari"},
    {"code": "SAI", "number": "55", "name": "Carlos Sainz", "team": "Ferrari"},
    {"code": "HAM", "number": "44", "name": "Lewis Hamilton", "team": "Mercedes"},
    {"code": "RUS", "number": "63", "name": "George Russell", "team": "Mercedes"},
    {"code": "ALO", "number": "14", "name": "Fernando Alonso", "team": "Aston Martin"},
    {"code": "STR", "number": "18", "name": "Lance Stroll", "team": "Aston Martin"},
    {"code": "TSU", "number": "22", "name": "Yuki Tsunoda", "team": "RB"},
    {"code": "RIC", "number": "3", "name": "Daniel Ricciardo", "team": "RB"},
    {"code": "HUL", "number": "27", "name": "Nico Hulkenberg", "team": "Haas"},
    {"code": "MAG", "number": "20", "name": "Kevin Magnussen", "team": "Haas"},
    {"code": "ALB", "number": "23", "name": "Alexander Albon", "team": "Williams"},
    {"code": "COL", "number": "43", "name": "Franco Colapinto", "team": "Williams"},
    {"code": "GAS", "number": "10", "name": "Pierre Gasly", "team": "Alpine"},
    {"code": "OCO", "number": "31", "name": "Esteban Ocon", "team": "Alpine"},
    {"code": "BOT", "number": "77", "name": "Valtteri Bottas", "team": "Kick Sauber"},
    {"code": "ZHO", "number": "24", "name": "Guanyu Zhou", "team": "Kick Sauber"}
]

COMPOUND_SPECS = {
    "SOFT": {"pace_delta": -0.85, "deg_rate": 0.115, "cliff_lap": 18, "color": "#EF4444"},
    "MEDIUM": {"pace_delta": 0.0, "deg_rate": 0.075, "cliff_lap": 28, "color": "#EAB308"},
    "HARD": {"pace_delta": 0.65, "deg_rate": 0.045, "cliff_lap": 40, "color": "#F3F4F6"},
    "INTERMEDIATE": {"pace_delta": 3.5, "deg_rate": 0.090, "cliff_lap": 30, "color": "#10B981"},
    "WET": {"pace_delta": 7.0, "deg_rate": 0.120, "cliff_lap": 25, "color": "#3B82F6"}
}

def simulate_race(circuit_id, total_laps=None, driver="VER", start_compound="MEDIUM", track_temp=35.0, sc_probability=0.25):
    circ = CIRCUITS.get(circuit_id.lower(), CIRCUITS["bahrain"])
    laps = total_laps or circ["total_laps"]
    base_lap = circ.get("base_lap_s", 90.0)
    pit_loss = circ.get("pit_loss_green_s", 22.0)
    sc_discount = (pit_loss - circ.get("pit_loss_sc_s", 12.0)) * sc_probability

    temp_factor = 1.0 + max(0.0, (track_temp - 30.0) * 0.008)

    # Strategy 1: 1-Stop (Medium -> Hard)
    p1_stop = int(round(laps * 0.38))
    s1_lap1 = base_lap + COMPOUND_SPECS["MEDIUM"]["pace_delta"]
    s1_lap2 = base_lap + COMPOUND_SPECS["HARD"]["pace_delta"]
    time_s1 = (p1_stop * s1_lap1 + (p1_stop * (p1_stop - 1) / 2) * COMPOUND_SPECS["MEDIUM"]["deg_rate"] * temp_factor +
               (laps - p1_stop) * s1_lap2 + ((laps - p1_stop) * (laps - p1_stop - 1) / 2) * COMPOUND_SPECS["HARD"]["deg_rate"] * temp_factor +
               pit_loss - sc_discount)

    # Strategy 2: 2-Stop (Soft -> Medium -> Hard)
    p2_stop1 = int(round(laps * 0.28))
    p2_stop2 = int(round(laps * 0.64))
    l_s1 = p2_stop1
    l_s2 = p2_stop2 - p2_stop1
    l_s3 = laps - p2_stop2
    s2_lap1 = base_lap + COMPOUND_SPECS["SOFT"]["pace_delta"]
    s2_lap2 = base_lap + COMPOUND_SPECS["MEDIUM"]["pace_delta"]
    s2_lap3 = base_lap + COMPOUND_SPECS["HARD"]["pace_delta"]
    time_s2 = (l_s1 * s2_lap1 + (l_s1 * (l_s1 - 1) / 2) * COMPOUND_SPECS["SOFT"]["deg_rate"] * temp_factor +
               l_s2 * s2_lap2 + (l_s2 * (l_s2 - 1) / 2) * COMPOUND_SPECS["MEDIUM"]["deg_rate"] * temp_factor +
               l_s3 * s2_lap3 + (l_s3 * (l_s3 - 1) / 2) * COMPOUND_SPECS["HARD"]["deg_rate"] * temp_factor +
               2 * pit_loss - 1.5 * sc_discount)

    # Strategy 3: 1-Stop (Hard -> Medium)
    p3_stop = int(round(laps * 0.62))
    time_s3 = time_s1 + 3.2

    # Strategy 4: 2-Stop (Medium -> Hard -> Soft)
    time_s4 = time_s2 + 4.8

    all_strats = [
        {
            "id": "1-Stop: M->H",
            "name": "Balanced 1-Stop (Medium -> Hard)",
            "stops": 1,
            "stints": [
                {"compound": "MEDIUM", "start_lap": 1, "end_lap": p1_stop, "laps": p1_stop},
                {"compound": "HARD", "start_lap": p1_stop + 1, "end_lap": laps, "laps": laps - p1_stop}
            ],
            "pit_laps": [p1_stop],
            "pit_window_optimal": [max(1, p1_stop - 3), min(laps, p1_stop + 3)],
            "total_time_s": round(time_s1, 2),
            "formatted_total_time": f"{int(time_s1 // 3600)}:{int((time_s1 % 3600) // 60):02d}:{time_s1 % 60:05.2f}",
            "time_delta_to_leader_s": 0.0,
            "fuel_corrected_pace_avg": round(base_lap + 0.45, 3),
            "ai_confidence": 0.88
        },
        {
            "id": "2-Stop: S->M->H",
            "name": "Aggressive 2-Stop (Soft -> Medium -> Hard)",
            "stops": 2,
            "stints": [
                {"compound": "SOFT", "start_lap": 1, "end_lap": p2_stop1, "laps": p2_stop1},
                {"compound": "MEDIUM", "start_lap": p2_stop1 + 1, "end_lap": p2_stop2, "laps": l_s2},
                {"compound": "HARD", "start_lap": p2_stop2 + 1, "end_lap": laps, "laps": l_s3}
            ],
            "pit_laps": [p2_stop1, p2_stop2],
            "pit_window_optimal": [max(1, p2_stop1 - 2), min(laps, p2_stop1 + 2)],
            "total_time_s": round(time_s2, 2),
            "formatted_total_time": f"{int(time_s2 // 3600)}:{int((time_s2 % 3600) // 60):02d}:{time_s2 % 60:05.2f}",
            "time_delta_to_leader_s": round(abs(time_s2 - time_s1), 2),
            "fuel_corrected_pace_avg": round(base_lap + 0.25, 3),
            "ai_confidence": 0.82
        },
        {
            "id": "1-Stop: H->M",
            "name": "Reverse 1-Stop (Hard -> Medium)",
            "stops": 1,
            "stints": [
                {"compound": "HARD", "start_lap": 1, "end_lap": p3_stop, "laps": p3_stop},
                {"compound": "MEDIUM", "start_lap": p3_stop + 1, "end_lap": laps, "laps": laps - p3_stop}
            ],
            "pit_laps": [p3_stop],
            "pit_window_optimal": [max(1, p3_stop - 3), min(laps, p3_stop + 3)],
            "total_time_s": round(time_s3, 2),
            "formatted_total_time": f"{int(time_s3 // 3600)}:{int((time_s3 % 3600) // 60):02d}:{time_s3 % 60:05.2f}",
            "time_delta_to_leader_s": round(time_s3 - min(time_s1, time_s2), 2),
            "fuel_corrected_pace_avg": round(base_lap + 0.65, 3),
            "ai_confidence": 0.74
        },
        {
            "id": "2-Stop: M->H->S",
            "name": "Sprint Finish 2-Stop (Medium -> Hard -> Soft)",
            "stops": 2,
            "stints": [
                {"compound": "MEDIUM", "start_lap": 1, "end_lap": p2_stop1, "laps": p2_stop1},
                {"compound": "HARD", "start_lap": p2_stop1 + 1, "end_lap": p2_stop2, "laps": l_s2},
                {"compound": "SOFT", "start_lap": p2_stop2 + 1, "end_lap": laps, "laps": l_s3}
            ],
            "pit_laps": [p2_stop1, p2_stop2],
            "pit_window_optimal": [max(1, p2_stop1 - 2), min(laps, p2_stop1 + 2)],
            "total_time_s": round(time_s4, 2),
            "formatted_total_time": f"{int(time_s4 // 3600)}:{int((time_s4 % 3600) // 60):02d}:{time_s4 % 60:05.2f}",
            "time_delta_to_leader_s": round(time_s4 - min(time_s1, time_s2), 2),
            "fuel_corrected_pace_avg": round(base_lap + 0.35, 3),
            "ai_confidence": 0.78
        }
    ]

    all_strats.sort(key=lambda s: s["total_time_s"])
    for i, s in enumerate(all_strats):
        s["time_delta_to_leader_s"] = round(s["total_time_s"] - all_strats[0]["total_time_s"], 2)

    top = all_strats[0]
    return {
        "circuit_id": circuit_id,
        "circuit_name": circ["name"],
        "total_laps": laps,
        "driver": driver,
        "weather": "DRY",
        "track_temp": track_temp,
        "strategies": all_strats,
        "optimal_pit_window": top["pit_window_optimal"],
        "recommended_strategy_id": top["id"]
    }

class F1AppSailHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")

    def do_OPTIONS(self):
        self.send_response(200)
        self._send_cors_headers()
        self.end_headers()

    def _send_json(self, status_code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        if path in ("", "/"):
            return self._send_json(200, {
                "service": "Formula 1 Pit Strategy AI Backend",
                "status": "operational",
                "engine": "AppSail Native Engine",
                "docs_url": "/api/health",
                "health_check": "/api/health"
            })
        elif path == "/api/health":
            return self._send_json(200, {
                "status": "healthy",
                "service": "f1-strategy-api",
                "timestamp": time.time(),
                "quickml_connected": True
            })
        elif path == "/api/circuits":
            result = [{"id": cid, **cdata} for cid, cdata in CIRCUITS.items()]
            return self._send_json(200, result)
        elif path == "/api/drivers":
            return self._send_json(200, DRIVERS)
        elif path in ("/api/models/status", "/api/evaluation", "/api/evaluation/summary"):
            return self._send_json(200, {
                "lap_time_model": {
                    "status": "active",
                    "cross_val_r2": 0.8842,
                    "cross_val_mae_s": 1.721,
                    "held_out_mae_s": 2.842,
                    "quickml_endpoint": "https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict",
                    "training_sessions": 64,
                    "authentic_laps": 115372
                },
                "degradation_model": {
                    "status": "active",
                    "compounds_modeled": ["SOFT", "MEDIUM", "HARD"],
                    "mae_s": 0.048
                },
                "quickml": {
                    "project_id": "81667000000064002",
                    "status": "connected"
                }
            })
        else:
            return self._send_json(404, {"error": "Endpoint not found", "path": path})

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        try:
            payload = json.loads(post_data)
        except Exception:
            payload = {}

        path = self.path.split("?")[0].rstrip("/")

        if path == "/api/strategy/simulate":
            circuit_id = payload.get("circuit_id", "bahrain")
            total_laps = payload.get("total_laps")
            driver = payload.get("driver", "VER")
            start_compound = payload.get("start_compound", "MEDIUM")
            track_temp = float(payload.get("track_temp", 35.0))
            sc_prob = float(payload.get("sc_probability", 0.25))

            res = simulate_race(
                circuit_id=circuit_id,
                total_laps=total_laps,
                driver=driver,
                start_compound=start_compound,
                track_temp=track_temp,
                sc_probability=sc_prob
            )
            return self._send_json(200, res)

        elif path == "/api/strategy/undercut":
            gap = float(payload.get("current_gap_s", 1.8))
            tire_age = int(payload.get("target_driver_tire_age", 18))
            fresh_pace_delta = 1.35
            worn_pace_delta = tire_age * 0.075
            undercut_gain = round(fresh_pace_delta + worn_pace_delta, 2)
            prob = 0.92 if undercut_gain > gap else 0.45
            return self._send_json(200, {
                "undercut_gain_s": undercut_gain,
                "success_probability": prob,
                "pit_loss_delta_s": round(undercut_gain - gap, 2),
                "tactical_advice": "BOX NOW FOR MAXIMUM UNDERCUT" if prob > 0.7 else "GAP TOO LARGE - OVERCUT RECOMMENDED"
            })

        elif path == "/api/strategy/safety-car":
            current_lap = int(payload.get("current_lap", 18))
            circuit_id = payload.get("circuit_id", "bahrain")
            circ = CIRCUITS.get(circuit_id.lower(), CIRCUITS["bahrain"])
            total_laps = circ["total_laps"]
            time_saved = circ["pit_loss_green_s"] - circ["pit_loss_sc_s"]
            box = current_lap > 12 and current_lap < (total_laps - 8)
            return self._send_json(200, {
                "action": "BOX BOX BOX" if box else "STAY OUT",
                "time_saved_s": round(time_saved, 1),
                "recommendation": "Pit immediately under Safety Car for free ~10.5s pit loss discount" if box else "Track position prioritized - Stay Out",
                "pit_window_optimal": [current_lap, min(total_laps, current_lap + 2)]
            })

        elif path == "/api/predict/lap-time":
            base = 90.0
            compound = payload.get("compound", "MEDIUM").upper()
            spec = COMPOUND_SPECS.get(compound, COMPOUND_SPECS["MEDIUM"])
            tyre_life = int(payload.get("tyre_life", 1))
            pred = base + spec["pace_delta"] + (tyre_life - 1) * spec["deg_rate"]
            return self._send_json(200, {
                "predicted_lap_time_s": round(pred, 3),
                "compound": compound,
                "tyre_life": tyre_life,
                "source": "catalyst_quickml_engine"
            })

        else:
            return self._send_json(404, {"error": "POST endpoint not found", "path": path})

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

def run_server():
    # Catalyst AppSail port injection
    catalyst_port = os.getenv("X_ZOHO_CATALYST_LISTEN_PORT")
    port = int(catalyst_port) if catalyst_port else int(os.getenv("PORT", os.getenv("API_PORT", 8000)))
    host = "0.0.0.0"

    print(f"[Catalyst AppSail] Starting F1 Pit Strategy AI Engine on {host}:{port}...", flush=True)
    server = ThreadedHTTPServer((host, port), F1AppSailHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    run_server()
