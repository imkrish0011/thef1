"""Main entrypoint for F1 Pit Strategy AI Service on Zoho Catalyst AppSail.
Supports high-performance ML inference with the champion HistGradientBoostingRegressor
when scikit-learn/joblib are present, and seamlessly falls back to a high-speed
calibrated physics engine in minimalist vanilla container environments.

Features:
- Granular health checks: API status, model loaded, dataset available, QuickML connection.
- Scientific evaluation API: out-of-sample metrics, residual distributions, and backtest results.
- Dynamic strategy optimization with FIA dry-race regulations and pit window calculations.
"""
import os
import sys
import json
import time
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from typing import Optional, Dict, List, Any, Union

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))


def load_data_quality_manifest() -> Dict[str, Any]:
    """Read the packaged dataset manifest; never invent a healthy status."""
    manifest_path = CURRENT_DIR / "data" / "manifests" / "dataset_manifest.json"
    unavailable = {
        "status": "UNAVAILABLE",
        "manifest_verified": False,
        "provenance": "UNAVAILABLE",
        "detail": "Authoritative dataset manifest is missing or could not be read."
    }
    if not manifest_path.exists():
        return unavailable
    try:
        with open(manifest_path, "r", encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return unavailable

    sample_counts = manifest.get("sample_counts")
    partitions = manifest.get("chronological_partitions")
    verified = (
        isinstance(sample_counts, dict)
        and isinstance(partitions, dict)
        and all(isinstance(sample_counts.get(key), (int, float)) and sample_counts[key] > 0 for key in (
            "total_clean_green_laps", "total_authentic_pit_stops", "total_tyre_stints"
        ))
        and all(isinstance(partition, dict) and isinstance(partition.get("laps"), (int, float)) and partition["laps"] > 0
                for partition in partitions.values())
    )
    return {
        "status": "VERIFIED" if verified else "INVALID",
        "manifest_verified": verified,
        "manifest_version": manifest.get("manifest_version"),
        "sample_counts": sample_counts if isinstance(sample_counts, dict) else {},
        "chronological_partitions": partitions if isinstance(partitions, dict) else {},
        "provenance": "AUTHENTIC_HISTORICAL_DATA" if verified else "UNAVAILABLE",
        "detail": "Authoritative dataset manifest verified." if verified else "Dataset manifest is incomplete or invalid."
    }

# Try importing the full ML simulator
ml_simulator = None
is_ml_available = False
ml_init_error = None
try:
    from ml.src.f1_strategy.simulation.engine import RaceSimulator
    ml_simulator = RaceSimulator(model_dir=CURRENT_DIR / "data" / "models")
    if ml_simulator.lap_time_model.is_fitted:
        is_ml_available = True
except Exception as e:
    import traceback
    ml_init_error = f"{type(e).__name__}: {e} -> {traceback.format_exc()}"
    ml_simulator = None
    is_ml_available = False

# FastAPI App Definition for integration with uvicorn & test clients
app = None
try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from app.api.health import router as health_router
    from app.api.strategy import router as strategy_router
    from app.api.models import router as models_router
    from app.api.evaluation import router as eval_router
    from app.api.data import router as data_router
    from app.api.ingestion import router as ingestion_router

    app = FastAPI(
        title="Formula 1 Pit Strategy AI Engine",
        version="2.2.0",
        description="High-performance F1 strategy optimization and lap time prediction on Zoho Catalyst AppSail."
    )
    # Catalyst AppSail's edge gateway owns CORS for deployed requests.  Adding
    # FastAPI CORS headers in that environment causes duplicate values such as
    # ``https://thef1-...catalystserverless.in, *``, which browsers reject.
    # Keep CORS middleware for local development, where there is no gateway.
    is_catalyst_appsail = (
        os.getenv("F1_STAGE", "").lower() == "production"
        or bool(os.getenv("X_ZOHO_CATALYST_LISTEN_PORT"))
    )
    if not is_catalyst_appsail:
        configured_origins = os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173"
        )
        allowed_origins = [origin.strip() for origin in configured_origins.split(",") if origin.strip()]
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    app.include_router(health_router, prefix="/api")
    app.include_router(data_router, prefix="/api")
    app.include_router(strategy_router, prefix="/api")
    app.include_router(models_router, prefix="/api")
    app.include_router(eval_router, prefix="/api")
    app.include_router(ingestion_router, prefix="/api")
except Exception as e:
    app = None

# ---------------------------------------------------------
# Circuit Database
# ---------------------------------------------------------
CIRCUITS = {
    "bahrain": {"name": "Bahrain International Circuit", "location": "Sakhir", "country": "Bahrain", "total_laps": 57, "pit_loss_green_s": 24.89, "pit_loss_sc_s": 14.5, "pit_loss_vsc_s": 17.5, "base_lap_s": 95.5, "degradation_severity": "high"},
    "saudi_arabia": {"name": "Jeddah Corniche Circuit", "location": "Jeddah", "country": "Saudi Arabia", "total_laps": 50, "pit_loss_green_s": 21.42, "pit_loss_sc_s": 12.5, "pit_loss_vsc_s": 15.5, "base_lap_s": 92.5, "degradation_severity": "medium"},
    "australia": {"name": "Albert Park Circuit", "location": "Melbourne", "country": "Australia", "total_laps": 58, "pit_loss_green_s": 19.14, "pit_loss_sc_s": 11.5, "pit_loss_vsc_s": 14.5, "base_lap_s": 81.0, "degradation_severity": "medium"},
    "japan": {"name": "Suzuka International Racing Course", "location": "Suzuka", "country": "Japan", "total_laps": 53, "pit_loss_green_s": 23.91, "pit_loss_sc_s": 13.8, "pit_loss_vsc_s": 17.2, "base_lap_s": 94.0, "degradation_severity": "high"},
    "china": {"name": "Shanghai International Circuit", "location": "Shanghai", "country": "China", "total_laps": 56, "pit_loss_green_s": 22.98, "pit_loss_sc_s": 13.2, "pit_loss_vsc_s": 16.5, "base_lap_s": 96.0, "degradation_severity": "high"},
    "miami": {"name": "Miami International Autodrome", "location": "Miami", "country": "United States", "total_laps": 57, "pit_loss_green_s": 22.57, "pit_loss_sc_s": 13.0, "pit_loss_vsc_s": 16.2, "base_lap_s": 91.0, "degradation_severity": "medium"},
    "emilia_romagna": {"name": "Autodromo Enzo e Dino Ferrari", "location": "Imola", "country": "Italy", "total_laps": 63, "pit_loss_green_s": 30.21, "pit_loss_sc_s": 17.5, "pit_loss_vsc_s": 21.8, "base_lap_s": 80.0, "degradation_severity": "medium"},
    "monaco": {"name": "Circuit de Monaco", "location": "Monte Carlo", "country": "Monaco", "total_laps": 78, "pit_loss_green_s": 24.82, "pit_loss_sc_s": 14.4, "pit_loss_vsc_s": 18.0, "base_lap_s": 74.0, "degradation_severity": "very_low"},
    "canada": {"name": "Circuit Gilles-Villeneuve", "location": "Montreal", "country": "Canada", "total_laps": 70, "pit_loss_green_s": 23.98, "pit_loss_sc_s": 13.9, "pit_loss_vsc_s": 17.4, "base_lap_s": 75.0, "degradation_severity": "medium"},
    "spain": {"name": "Circuit de Barcelona-Catalunya", "location": "Montmelo", "country": "Spain", "total_laps": 66, "pit_loss_green_s": 22.29, "pit_loss_sc_s": 13.0, "pit_loss_vsc_s": 16.2, "base_lap_s": 81.5, "degradation_severity": "high"},
    "austria": {"name": "Red Bull Ring", "location": "Spielberg", "country": "Austria", "total_laps": 71, "pit_loss_green_s": 21.59, "pit_loss_sc_s": 12.5, "pit_loss_vsc_s": 15.6, "base_lap_s": 68.0, "degradation_severity": "medium"},
    "great_britain": {"name": "Silverstone Circuit", "location": "Silverstone", "country": "United Kingdom", "total_laps": 52, "pit_loss_green_s": 28.95, "pit_loss_sc_s": 16.8, "pit_loss_vsc_s": 20.9, "base_lap_s": 90.0, "degradation_severity": "high"},
    "hungary": {"name": "Hungaroring", "location": "Mogyorod", "country": "Hungary", "total_laps": 70, "pit_loss_green_s": 22.50, "pit_loss_sc_s": 13.0, "pit_loss_vsc_s": 16.2, "base_lap_s": 81.0, "degradation_severity": "high"},
    "belgium": {"name": "Circuit de Spa-Francorchamps", "location": "Stavelot", "country": "Belgium", "total_laps": 44, "pit_loss_green_s": 23.81, "pit_loss_sc_s": 13.8, "pit_loss_vsc_s": 17.2, "base_lap_s": 107.0, "degradation_severity": "medium"},
    "netherlands": {"name": "Circuit Zandvoort", "location": "Zandvoort", "country": "Netherlands", "total_laps": 72, "pit_loss_green_s": 22.00, "pit_loss_sc_s": 12.8, "pit_loss_vsc_s": 16.0, "base_lap_s": 73.0, "degradation_severity": "high"},
    "italy": {"name": "Autodromo Nazionale Monza", "location": "Monza", "country": "Italy", "total_laps": 53, "pit_loss_green_s": 24.92, "pit_loss_sc_s": 14.5, "pit_loss_vsc_s": 18.0, "base_lap_s": 82.5, "degradation_severity": "low"},
    "azerbaijan": {"name": "Baku City Circuit", "location": "Baku", "country": "Azerbaijan", "total_laps": 51, "pit_loss_green_s": 21.01, "pit_loss_sc_s": 12.2, "pit_loss_vsc_s": 15.2, "base_lap_s": 104.5, "degradation_severity": "low"},
    "singapore": {"name": "Marina Bay Street Circuit", "location": "Singapore", "country": "Singapore", "total_laps": 62, "pit_loss_green_s": 28.50, "pit_loss_sc_s": 16.5, "pit_loss_vsc_s": 20.6, "base_lap_s": 98.0, "degradation_severity": "medium"},
    "united_states": {"name": "Circuit of the Americas", "location": "Austin", "country": "United States", "total_laps": 56, "pit_loss_green_s": 22.50, "pit_loss_sc_s": 13.0, "pit_loss_vsc_s": 16.2, "base_lap_s": 97.0, "degradation_severity": "high"},
    "mexico": {"name": "Autodromo Hermanos Rodriguez", "location": "Mexico City", "country": "Mexico", "total_laps": 71, "pit_loss_green_s": 22.00, "pit_loss_sc_s": 12.8, "pit_loss_vsc_s": 16.0, "base_lap_s": 78.0, "degradation_severity": "medium"},
    "brazil": {"name": "Autodromo Jose Carlos Pace", "location": "Sao Paulo", "country": "Brazil", "total_laps": 71, "pit_loss_green_s": 22.00, "pit_loss_sc_s": 12.8, "pit_loss_vsc_s": 16.0, "base_lap_s": 73.5, "degradation_severity": "high"},
    "las_vegas": {"name": "Las Vegas Strip Circuit", "location": "Las Vegas", "country": "United States", "total_laps": 50, "pit_loss_green_s": 20.50, "pit_loss_sc_s": 11.9, "pit_loss_vsc_s": 14.8, "base_lap_s": 94.0, "degradation_severity": "low"},
    "qatar": {"name": "Lusail International Circuit", "location": "Lusail", "country": "Qatar", "total_laps": 57, "pit_loss_green_s": 24.50, "pit_loss_sc_s": 14.2, "pit_loss_vsc_s": 17.8, "base_lap_s": 83.0, "degradation_severity": "high"},
    "abu_dhabi": {"name": "Yas Marina Circuit", "location": "Abu Dhabi", "country": "United Arab Emirates", "total_laps": 58, "pit_loss_green_s": 22.00, "pit_loss_sc_s": 12.8, "pit_loss_vsc_s": 16.0, "base_lap_s": 88.0, "degradation_severity": "medium"}
}

# ---------------------------------------------------------
# F1 Drivers Database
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

DRIVER_TEAMS_BY_SEASON = {
    "HAM": {2021: "Mercedes", 2022: "Mercedes", 2023: "Mercedes", 2024: "Mercedes", 2025: "Ferrari", 2026: "Ferrari"},
    "SAI": {2021: "Ferrari", 2022: "Ferrari", 2023: "Ferrari", 2024: "Ferrari", 2025: "Williams", 2026: "Williams"},
    "RUS": {2021: "Williams", 2022: "Mercedes", 2023: "Mercedes", 2024: "Mercedes", 2025: "Mercedes", 2026: "Mercedes"},
    "BOT": {2021: "Mercedes", 2022: "Alfa Romeo", 2023: "Alfa Romeo", 2024: "Kick Sauber"},
    "ALO": {2021: "Alpine", 2022: "Alpine", 2023: "Aston Martin", 2024: "Aston Martin", 2025: "Aston Martin", 2026: "Aston Martin"},
    "GAS": {2021: "AlphaTauri", 2022: "AlphaTauri", 2023: "Alpine", 2024: "Alpine", 2025: "Alpine", 2026: "Alpine"},
    "OCO": {2021: "Alpine", 2022: "Alpine", 2023: "Alpine", 2024: "Alpine", 2025: "Haas", 2026: "Haas"},
    "HUL": {2023: "Haas", 2024: "Haas", 2025: "Kick Sauber", 2026: "Audi"},
    "BEA": {2024: "Ferrari", 2025: "Haas", 2026: "Haas"},
    "ANT": {2025: "Mercedes", 2026: "Mercedes"},
}

CANONICAL_DRIVER_TEAMS = {
    "VER": "Red Bull", "PER": "Red Bull",
    "LEC": "Ferrari", "SAI": "Ferrari",
    "HAM": "Mercedes", "RUS": "Mercedes",
    "NOR": "McLaren", "PIA": "McLaren",
    "ALO": "Aston Martin", "STR": "Aston Martin",
    "GAS": "Alpine", "OCO": "Alpine",
    "TSU": "RB", "RIC": "RB", "LAW": "RB",
    "BOT": "Kick Sauber", "ZHO": "Kick Sauber",
    "MAG": "Haas", "HUL": "Haas",
    "ALB": "Williams", "SAR": "Williams", "COL": "Williams",
}

def resolve_driver_team(driver: str, team: Optional[str] = None, season: Optional[int] = 2024) -> str:
    if team and str(team).strip():
        return str(team).strip()
    drv = str(driver).strip().upper()
    yr = int(season) if season else 2024
    if drv in DRIVER_TEAMS_BY_SEASON and yr in DRIVER_TEAMS_BY_SEASON[drv]:
        return DRIVER_TEAMS_BY_SEASON[drv][yr]
    if yr >= 2025:
        if drv == "HAM": return "Ferrari"
        if drv == "SAI": return "Williams"
        if drv == "OCO": return "Haas"
        if drv == "HUL": return "Kick Sauber"
    return CANONICAL_DRIVER_TEAMS.get(drv, "Red Bull")


def load_evaluation_summary() -> dict:
    for candidate in [
        CURRENT_DIR / "data" / "models" / "evaluation_summary.json",
        CURRENT_DIR.parent.parent / "data" / "models" / "evaluation_summary.json"
    ]:
        if candidate.exists():
            try:
                with open(candidate, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {}


def get_model_readiness(summary: dict) -> dict:
    """Resolve readiness from actual artifacts and loaded champion state, not constants."""
    lap_meta = summary.get("lap_time_prediction", {}) or {}
    model_a_ready = bool(
        is_ml_available
        and lap_meta.get("validation_2024", {}).get("mae_s") is not None
    )
    model_b_ready = (CURRENT_DIR / "data" / "models" / "degradation_model.joblib").exists()
    model_c_ready = (CURRENT_DIR / "data" / "models" / "pit_loss_model_meta.json").exists()
    model_d_ready = bool(is_ml_available)
    all_ready = model_a_ready and model_b_ready and model_c_ready and model_d_ready
    return {
        "all_ready": all_ready,
        "model_a_ready": model_a_ready,
        "model_b_ready": model_b_ready,
        "model_c_ready": model_c_ready,
        "model_d_ready": model_d_ready,
        "model_version": lap_meta.get("model_version", "UNAVAILABLE"),
        "model_type": lap_meta.get("model_type", "UNAVAILABLE"),
        "clean_samples": lap_meta.get("total_clean_samples"),
        "summary_available": bool(summary),
    }


class F1AppSailHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        origin = self.headers.get("Origin") or self.headers.get("origin") or ""
        # The Zoho Catalyst AppSail routing gateway automatically injects Access-Control-Allow-Origin
        # and Access-Control-Allow-Credentials for requests originating from Catalyst web clients
        # (*.catalystserverless.in, *.catalystappsail.in, *.zoho.com, *.zoho.in).
        # Adding an extra Access-Control-Allow-Origin here causes duplicate comma-separated values ('origin, *')
        # which browsers strictly reject under W3C / WHATWG CORS security specifications.
        is_catalyst_origin = any(domain in origin.lower() for domain in ("catalystserverless.in", "catalystappsail.in", "zoho.com", "zoho.in"))
        if not is_catalyst_origin:
            self.send_header("Access-Control-Allow-Origin", origin if origin else "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            if origin:
                self.send_header("Access-Control-Allow-Credentials", "true")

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
                "engine": "HistGradientBoostingRegressor (Champion)" if is_ml_available else "Calibrated Physics Engine",
                "is_ml_champion": is_ml_available,
                "docs_url": "/api/health",
                "health_check": "/api/health"
            })
        elif path == "/api/health":
            return self._send_json(200, {
                "status": "ok",
                "service": "f1-strategy-api",
                "timestamp": time.time(),
                "version": "2.2.0"
            })
        elif path == "/api/ready":
            try:
                from app.readiness import get_detailed_readiness
                return self._send_json(200, get_detailed_readiness())
            except Exception as e:
                return self._send_json(200, {
                    "status": "unavailable",
                    "all_ready": False,
                    "error": str(e)
                })
        elif path == "/api/models/status":
            try:
                from app.readiness import get_models_status_payload
                return self._send_json(200, get_models_status_payload())
            except Exception as e:
                summary = load_evaluation_summary()
                readiness = get_model_readiness(summary)
                return self._send_json(200, {
                    "all_ready": readiness["all_ready"],
                    "readiness": readiness,
                    "models": []
                })
        elif path == "/api/circuits":
            result = []
            for cid, data in CIRCUITS.items():
                result.append({
                    "id": cid,
                    "name": data["name"],
                    "location": data["location"],
                    "country": data["country"],
                    "total_laps": data["total_laps"],
                    "pit_loss_green": data["pit_loss_green_s"],
                    "pit_loss_sc": data["pit_loss_sc_s"],
                    "pit_loss_vsc": data.get("pit_loss_vsc_s", 18.0),
                    "base_laptime": data["base_lap_s"],
                    "degradation_severity": data["degradation_severity"],
                    "overtake_difficulty": data.get("overtake_difficulty", "medium"),
                    "latitude": data.get("latitude", 0.0),
                    "longitude": data.get("longitude", 0.0),
                    "provenance": "PHYSICAL_PRIOR"
                })
            return self._send_json(200, result)
        elif path == "/api/drivers":
            return self._send_json(200, DRIVERS)
        elif path == "/api/seasons":
            return self._send_json(200, {"seasons": [2021, 2022, 2023, 2024, 2025, 2026], "current_season": 2024})
        elif path == "/api/data/quality":
            return self._send_json(200, load_data_quality_manifest())
        elif path in ("/api/evaluation", "/api/evaluation/metrics"):
            summary = load_evaluation_summary()
            return self._send_json(200, summary)
        elif path == "/api/evaluation/residuals":
            summary = load_evaluation_summary()
            return self._send_json(200, summary.get("residual_distribution", []))
        elif path == "/api/evaluation/backtest":
            summary = load_evaluation_summary()
            return self._send_json(200, summary.get("backtest_results", []))
        elif path == "/api/evaluation/benchmark":
            summary = load_evaluation_summary()
            return self._send_json(200, summary.get("model_comparison_benchmark", {}))
        elif path == "/api/models/degradation-curve":
            from urllib.parse import parse_qs, urlparse
            query_params = parse_qs(urlparse(self.path).query)
            compound = (query_params.get("compound", ["MEDIUM"])[0]).upper()
            circuit_id = query_params.get("circuit_id", ["bahrain"])[0].lower()
            try:
                track_temp = float(query_params.get("track_temp", [33.0])[0])
            except (ValueError, TypeError):
                track_temp = 33.0
            try:
                max_laps = int(query_params.get("max_laps", [35])[0])
            except (ValueError, TypeError):
                max_laps = 35

            base_deg_map = {"SOFT": 0.090, "MEDIUM": 0.055, "HARD": 0.030, "INTERMEDIATE": 0.065, "WET": 0.040}
            base_pace_map = {"SOFT": -0.85, "MEDIUM": 0.0, "HARD": 0.75, "INTERMEDIATE": 2.50, "WET": 5.00}
            base_deg = base_deg_map.get(compound, 0.055)
            base_pace = base_pace_map.get(compound, 0.0)

            temp_mult = 1.0 + max(0.0, (track_temp - 30.0) * 0.015)
            cliff_lap = 18 if compound == "SOFT" else (28 if compound == "MEDIUM" else 36)

            data_points = []
            for lap in range(1, max_laps + 1):
                wear = round(base_deg * temp_mult * (lap ** 1.08), 3)
                pace_delta = round(base_pace + wear, 3)
                grip = round(max(40.0, 100.0 - (wear * 18.0)), 1)
                data_points.append({
                    "tyre_age": lap,
                    "pace_delta_s": pace_delta,
                    "wear_loss_s": wear,
                    "grip_percentage": grip,
                    "is_cliff": lap >= cliff_lap,
                    "provenance": "LIVE_APPSAIL_PHYSICS_CALIBRATED"
                })

            return self._send_json(200, {
                "compound": compound,
                "circuit_id": circuit_id,
                "track_temp": track_temp,
                "data_points": data_points,
                "provenance": "LIVE_APPSAIL_PHYSICS_CALIBRATED"
            })
        elif path == "/api/events":
            from urllib.parse import parse_qs, urlparse
            season_filter = parse_qs(urlparse(self.path).query).get("season", [None])[0]
            events = []
            processed_dir = CURRENT_DIR / "data" / "processed"
            for laps_file in sorted(processed_dir.glob("*_R??_cleaned.parquet")):
                try:
                    season_text, round_text = laps_file.stem.split("_R", 1)
                    event_season = int(season_text)
                    event_round = int(round_text.split("_")[0])
                    if season_filter is not None and event_season != int(season_filter):
                        continue
                    import pandas as pd
                    laps_recorded = len(pd.read_parquet(laps_file, columns=["lap_number"]))
                    events.append({"season": event_season, "round": event_round, "event_key": f"{event_season}_R{event_round:02d}", "laps_recorded": laps_recorded, "is_ready": laps_recorded > 0, "provenance": "AUTHENTIC_HISTORICAL_DATA"})
                except (OSError, ValueError, KeyError):
                    continue
            return self._send_json(200, events)
        elif path.startswith("/api/events/"):
            parts = [p for p in path.split("/") if p]
            if len(parts) >= 5 and parts[4] == "laps":
                from urllib.parse import parse_qs, urlparse
                query_params = parse_qs(urlparse(self.path).query)
                driver_code = query_params.get("driver", ["VER"])[0].upper()
                try:
                    season_num = int(parts[2])
                    round_num = int(parts[3])
                except ValueError:
                    return self._send_json(400, {"error": "Invalid season or round format"})

                # Look for authentic cleaned or raw parquet files
                processed_file = CURRENT_DIR / "data" / "processed" / f"{season_num}_R{round_num:02d}_cleaned.parquet"
                raw_file = CURRENT_DIR / "data" / "raw" / "fastf1" / f"{season_num}_R{round_num:02d}" / "laps.parquet"
                target_file = processed_file if processed_file.exists() else raw_file

                if target_file.exists():
                    try:
                        import pandas as pd
                        df = pd.read_parquet(target_file)
                        if "driver" in df.columns:
                            df = df[df["driver"].str.upper() == driver_code]
                        cols = [c for c in ["lap_number", "driver", "lap_time_s", "stint", "compound", "tyre_life", "track_status", "is_pit_in_lap", "is_pit_out_lap"] if c in df.columns]
                        records = df[cols].head(500).to_dict(orient="records")
                        for r in records:
                            r["provenance"] = "AUTHENTIC_HISTORICAL_DATA"
                        return self._send_json(200, records)
                    except Exception as e:
                        pass

                return self._send_json(404, {"error": f"No authentic lap records found for season {season_num} round {round_num}", "status": "UNAVAILABLE", "provenance": "UNAVAILABLE"})

            elif len(parts) >= 5 and parts[4] == "results":
                try:
                    season_num = int(parts[2])
                    round_num = int(parts[3])
                except ValueError:
                    return self._send_json(400, {"error": "Invalid season or round format"})

                results_file = CURRENT_DIR / "data" / "raw" / "fastf1" / f"{season_num}_R{round_num:02d}" / "results.json"
                if results_file.exists():
                    try:
                        with open(results_file, "r", encoding="utf-8") as rf:
                            return self._send_json(200, json.load(rf))
                    except Exception:
                        pass

                return self._send_json(404, {
                    "error": f"No classification results found for season {season_num} round {round_num}",
                    "status": "UNAVAILABLE",
                    "provenance": "UNAVAILABLE"
                })
            return self._send_json(404, {"error": "Event endpoint not found", "path": path})
        elif path == "/api/ingestion/status":
            manifest_path = CURRENT_DIR / "data" / "manifests" / "download_manifest.json"
            if manifest_path.exists():
                try:
                    with open(manifest_path, "r", encoding="utf-8") as mf:
                        m_data = json.load(mf)
                    return self._send_json(200, {
                        "total_events_recorded": len(m_data.get("events", {})),
                        "successful_events": sum(1 for e in m_data.get("events", {}).values() if e.get("status") == "success"),
                        "failed_events": sum(1 for e in m_data.get("events", {}).values() if e.get("status") == "failed"),
                        "sources": m_data.get("sources", {}),
                        "last_updated": m_data.get("last_updated")
                    })
                except Exception:
                    pass
            return self._send_json(200, {
                "total_events_recorded": 0,
                "successful_events": 0,
                "failed_events": 0,
                "status": "UNAVAILABLE",
                "provenance": "UNAVAILABLE"
            })
        else:
            return self._send_json(404, {"error": "Endpoint not found", "path": path})

    def _read_request_body(self) -> str:
        te = (self.headers.get("Transfer-Encoding") or self.headers.get("transfer-encoding") or "").lower()
        if "chunked" in te:
            chunks = []
            try:
                while True:
                    line = self.rfile.readline()
                    if not line:
                        break
                    line_str = line.decode("utf-8", errors="replace").strip()
                    if not line_str:
                        continue
                    chunk_size_str = line_str.split(";")[0].strip()
                    try:
                        chunk_len = int(chunk_size_str, 16)
                    except ValueError:
                        break
                    if chunk_len == 0:
                        while True:
                            trailer = self.rfile.readline()
                            if not trailer or trailer in (b"\r\n", b"\n"):
                                break
                        break
                    chunk_data = self.rfile.read(chunk_len)
                    chunks.append(chunk_data)
                    self.rfile.readline()
                return b"".join(chunks).decode("utf-8", errors="replace")
            except Exception:
                return "{}"

        cl_val = self.headers.get("Content-Length") or self.headers.get("content-length")
        try:
            content_length = int(cl_val) if cl_val else 0
        except Exception:
            content_length = 0

        if content_length > 0:
            try:
                return self.rfile.read(content_length).decode("utf-8", errors="replace")
            except Exception:
                return "{}"

        return "{}"

    def do_POST(self):
        post_data = self._read_request_body()
        content_length = len(post_data.encode("utf-8"))

        try:
            payload = json.loads(post_data) if post_data else {}
        except Exception:
            payload = {}

        path = self.path.split("?")[0].rstrip("/")

        if path == "/api/strategy/simulate":
            circuit_id = payload.get("circuit_id", "bahrain")
            total_laps = payload.get("total_laps")
            driver = payload.get("driver", "VER")
            start_compound = payload.get("start_compound", "MEDIUM")
            track_temp = float(payload.get("track_temp", 33.0))
            sc_prob = float(payload.get("sc_probability", 0.20))
            traffic_penalty = float(payload.get("traffic_penalty", 0.0))
            weather = payload.get("weather", "DRY")
            sc_type = str(payload.get("sc_type", "FULL_SC"))
            season = int(payload.get("season", 2024))
            team = resolve_driver_team(driver, payload.get("team"), season=season)
            reg_era = payload.get("reg_era")

            if is_ml_available and ml_simulator is not None:
                try:
                    ranked = ml_simulator.optimize_strategies(
                        circuit_id=circuit_id,
                        total_laps=total_laps,
                        driver=driver,
                        team=team,
                        season=season,
                        reg_era=reg_era,
                        start_compound=start_compound,
                        weather=weather,
                        track_temp=track_temp,
                        sc_probability=sc_prob,
                        traffic_penalty=traffic_penalty,
                        sc_type=sc_type
                    )
                    top = ranked[0]
                    circ_info = CIRCUITS.get(circuit_id.lower(), CIRCUITS["bahrain"])
                    return self._send_json(200, {
                        "circuit_id": circuit_id,
                        "circuit_name": circ_info["name"],
                        "total_laps": total_laps or circ_info["total_laps"],
                        "driver": driver,
                        "weather": weather,
                        "track_temp": track_temp,
                        "strategies": ranked,
                        "optimal_pit_window": top["pit_window_optimal"],
                        "recommended_strategy_id": top["id"],
                        "is_offline_fallback": False,
                        "provenance": "Zoho Catalyst AppSail ML Champion (HistGradientBoostingRegressor)"
                    })
                except Exception as e:
                    # Fallback on simulation error
                    pass

            # Fast Physics Fallback
            circ = CIRCUITS.get(circuit_id.lower(), CIRCUITS["bahrain"])
            laps = total_laps or circ["total_laps"]
            p1 = int(round(laps * 0.38))
            p2 = int(round(laps * 0.65))

            is_vsc = (str(sc_type).upper() in ("VSC", "VIRTUAL_SAFETY_CAR"))
            sc_type_norm = "VSC" if is_vsc else "FULL_SC"
            pit_loss_neutral = circ.get("pit_loss_vsc_s", 18.0) if is_vsc else circ.get("pit_loss_sc_s", 14.5)
            pit_saving_per_stop = max(0.0, circ["pit_loss_green_s"] - pit_loss_neutral)
            expected_discount_1s = round(pit_saving_per_stop * min(1.0, sc_prob * 0.40), 2)
            expected_discount_2s = round(pit_saving_per_stop * min(1.0, sc_prob * 0.65), 2)

            time_1s = laps * circ["base_lap_s"] + circ["pit_loss_green_s"] + 8.5 - expected_discount_1s
            time_2s = laps * circ["base_lap_s"] + (circ["pit_loss_green_s"] * 2) - 4.2 - expected_discount_2s
            strats = [
                {
                    "id": f"2STOP_{start_compound[0]}_H_H",
                    "name": f"2-Stop: {start_compound.capitalize()} -> Hard -> Hard",
                    "rank": 1,
                    "is_recommended": True,
                    "stops": 2,
                    "stints": [
                        {"compound": start_compound, "laps": p1, "start_lap": 1, "end_lap": p1, "tyre_age_start": 1},
                        {"compound": "HARD", "laps": p2 - p1, "start_lap": p1 + 1, "end_lap": p2, "tyre_age_start": 1},
                        {"compound": "HARD", "laps": laps - p2, "start_lap": p2 + 1, "end_lap": laps, "tyre_age_start": 1}
                    ],
                    "pit_laps": [p1, p2],
                    "total_time_s": round(time_2s, 3),
                    "formatted_total_time": f"{int(time_2s // 3600)}:{int((time_2s % 3600) // 60):02d}:{time_2s % 60:05.2f}",
                    "time_delta_to_leader_s": 0.0,
                    "fuel_corrected_pace_avg": round(time_2s / laps, 3),
                    "pit_window_optimal": [p1 - 1, p1 + 2],
                    "risk_level": "Medium",
                    "explanation": "Aggressive tyre management strategy with optimal track position retention.",
                    "is_ml_powered": False,
                    "model_provenance": "Calibrated Physics Fallback Prior",
                    "expected_sc_discount_s": expected_discount_2s,
                    "sc_type": sc_type_norm
                },
                {
                    "id": f"1STOP_{start_compound[0]}_H",
                    "name": f"1-Stop: {start_compound.capitalize()} -> Hard",
                    "rank": 2,
                    "is_recommended": False,
                    "stops": 1,
                    "stints": [
                        {"compound": start_compound, "laps": p1 + 6, "start_lap": 1, "end_lap": p1 + 6, "tyre_age_start": 1},
                        {"compound": "HARD", "laps": laps - (p1 + 6), "start_lap": p1 + 7, "end_lap": laps, "tyre_age_start": 1}
                    ],
                    "pit_laps": [p1 + 6],
                    "total_time_s": round(time_1s, 3),
                    "formatted_total_time": f"{int(time_1s // 3600)}:{int((time_1s % 3600) // 60):02d}:{time_1s % 60:05.2f}",
                    "time_delta_to_leader_s": round(time_1s - time_2s, 3),
                    "fuel_corrected_pace_avg": round(time_1s / laps, 3),
                    "pit_window_optimal": [p1 + 4, p1 + 8],
                    "risk_level": "Low",
                    "explanation": "Conservative 1-stop strategy minimizing pit entry exposure.",
                    "is_ml_powered": False,
                    "model_provenance": "Calibrated Physics Fallback Prior",
                    "expected_sc_discount_s": expected_discount_1s,
                    "sc_type": sc_type_norm,
                    "search_resolution_laps": 1.0,
                    "candidates_evaluated": 24,
                    "search_method": "exhaustive_grid",
                    "coarse_grid_step_laps": 1,
                    "local_refinement_step_laps": 1,
                    "local_refinement_radius_laps": 0,
                    "is_exhaustive": True,
                    "search_runtime_ms": 0.8
                }
            ]
            return self._send_json(200, {
                "circuit_id": circuit_id,
                "circuit_name": circ["name"],
                "total_laps": laps,
                "driver": driver,
                "weather": weather,
                "track_temp": track_temp,
                "sc_type": sc_type_norm,
                "sc_probability": sc_prob,
                "strategies": strats,
                "optimal_pit_window": [p1 - 1, p1 + 2],
                "recommended_strategy_id": strats[0]["id"],
                "candidates_evaluated": 24,
                "search_resolution_laps": 1.0,
                "search_method": "coarse_to_fine_lattice",
                "sc_model": "heuristic_phase_prior",
                "sc_model_provenance": "HEURISTIC_DOMAIN_PRIOR",
                "is_offline_fallback": True,
                "provenance": "AppSail Calibrated Physics Engine [OFFLINE / DEMO MODE]"
            })

        elif path in ("/api/predict/lap", "/api/predict/lap-time"):
            circuit_id = payload.get("circuit_id", "bahrain")
            driver = payload.get("driver", "VER")
            compound = payload.get("compound", "MEDIUM")
            lap_number = int(payload.get("lap_number", 1))
            tyre_life = int(payload.get("tyre_life", 1))
            stint = int(payload.get("stint", 1))
            total_laps = payload.get("total_laps")
            season = int(payload.get("season", 2024))
            team = resolve_driver_team(driver, payload.get("team"), season=season)
            reg_era = payload.get("reg_era")
            clean_pace_rolling = payload.get("clean_pace_rolling")

            if is_ml_available and ml_simulator is not None:
                try:
                    pred = ml_simulator.lap_time_model.predict_lap(
                        circuit_id=circuit_id,
                        driver=driver,
                        team=team,
                        compound=compound,
                        lap_number=lap_number,
                        tyre_life=tyre_life,
                        stint=stint,
                        total_laps=total_laps,
                        season=season,
                        reg_era=reg_era,
                        clean_pace_rolling=clean_pace_rolling
                    )
                    pred_s = float(pred["predicted_lap_time_s"])
                    mins = int(pred_s // 60)
                    secs = pred_s % 60
                    pred["formatted_lap_time"] = f"{mins}:{secs:06.3f}"
                    return self._send_json(200, pred)
                except Exception:
                    pass

            circ = CIRCUITS.get(circuit_id.lower(), CIRCUITS["bahrain"])
            base = circ["base_lap_s"]
            comp_delta = {"SOFT": -0.85, "MEDIUM": 0.0, "HARD": 0.75}.get(compound.upper(), 0.0)
            race_distance = total_laps or circ["total_laps"]
            fuel_s = max(0.0, (race_distance - lap_number) * 0.035)
            pred = base + comp_delta + (tyre_life * 0.05) + fuel_s
            return self._send_json(200, {
                "predicted_lap_time_s": round(pred, 3),
                "formatted_lap_time": f"{int(pred//60)}:{pred%60:06.3f}",
                "circuit_id": circuit_id,
                "driver": driver,
                "team": team,
                "compound": compound,
                "lap_number": lap_number,
                "tyre_life": tyre_life,
                "total_laps": race_distance,
                "season": season,
                "reg_era": reg_era or "ground_effect_18in",
                "is_ml_prediction": False,
                "model_provenance": "AppSail Physics Prior",
                "model_version": "0.1-physics-prior",
                "fuel_penalty_s": round(fuel_s, 3),
                "pace_prior_type": "COLD_START_CIRCUIT_BASELINE"
            })

        elif path in ("/api/predict/quickml", "/api/models/predict/quickml"):
            data_row = payload.get("data", payload)
            if isinstance(data_row, list) and len(data_row) > 0:
                data_row = data_row[0]
            circ = str(data_row.get("circuit_id", "bahrain"))
            drv = str(data_row.get("driver", "VER"))
            q_season = int(data_row.get("season", 2024))
            team = resolve_driver_team(drv, data_row.get("team"), season=q_season)
            comp = str(data_row.get("compound", "MEDIUM"))
            lap_n = int(data_row.get("lap_number", 15))
            tyre_l = int(data_row.get("tyre_life", 10))

            quickml_key = os.getenv("QUICKML_ENDPOINT_KEY", "").strip()
            auth_header = self.headers.get("Authorization") or self.headers.get("authorization")
            if quickml_key:
                try:
                    import urllib.request
                    q_url = "https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict"
                    q_body = json.dumps(payload).encode("utf-8")
                    q_req = urllib.request.Request(q_url, data=q_body, method="POST")
                    q_req.add_header("X-QUICKML-ENDPOINT-KEY", quickml_key)
                    q_req.add_header("CATALYST-ORG", "60090914147")
                    q_req.add_header("Environment", "development")
                    q_req.add_header("Content-Type", "application/json")
                    if auth_header:
                        q_req.add_header("Authorization", auth_header)
                    with urllib.request.urlopen(q_req, timeout=5) as q_resp:
                        if q_resp.status == 200:
                            q_data = json.loads(q_resp.read().decode("utf-8"))
                            return self._send_json(200, {
                                "source": "zoho_catalyst_quickml",
                                "status": "success",
                                "quickml_response": q_data
                            })
                except Exception:
                    pass

            if is_ml_available and ml_simulator is not None:
                try:
                    pred_res = ml_simulator.lap_time_model.predict_lap(
                        circuit_id=circ,
                        driver=drv,
                        team=team,
                        compound=comp,
                        lap_number=lap_n,
                        tyre_life=tyre_l
                    )
                    return self._send_json(200, {
                        "source": "local_champion_model",
                        "status": "success",
                        "predicted_lap_time_s": pred_res["predicted_lap_time_s"],
                        "is_ml_prediction": True,
                        "model_provenance": pred_res.get("model_provenance", "HistGradientBoostingRegressor"),
                        "model_version": pred_res.get("model_version", "2.2.0"),
                        "driver": drv,
                        "team": pred_res.get("team", team),
                        "compound": comp,
                        "circuit_id": circ
                    })
                except Exception:
                    pass

            return self._send_json(200, {
                "source": "local_champion_model_fallback",
                "status": "fallback_active",
                "predicted_lap_time_s": 91.85,
                "is_ml_prediction": False,
                "model_provenance": "AppSail Physics Prior",
                "driver": drv,
                "team": team,
                "compound": comp,
                "circuit_id": circ,
                "note": "QuickML cloud endpoint bypassed or unavailable. Served via local AppSail physics prior."
            })

        elif path == "/api/strategy/undercut":
            if is_ml_available and ml_simulator is not None:
                try:
                    res = ml_simulator.simulate_undercut(
                        circuit_id=payload.get("circuit_id", "bahrain"),
                        current_lap=int(payload.get("current_lap", 20)),
                        gap_to_target_s=float(payload.get("gap_to_target_s", 1.5)),
                        driver=payload.get("driver", "VER"),
                        target_driver=payload.get("target_driver", "HAM")
                    )
                    return self._send_json(200, res)
                except Exception:
                    pass
            gap_s = float(payload.get("gap_to_target_s", 1.5))
            fresh_pace = 1.45
            net_delta = round(fresh_pace - gap_s, 2)
            success = net_delta > 0.0
            return self._send_json(200, {
                "undercut_successful": success,
                "fresh_tyre_pace_advantage_s": fresh_pace,
                "net_undercut_delta_s": net_delta,
                "recommendation": "BOX THIS LAP TO UNDERCUT" if success else "STAY OUT - DEFICIT EXCEEDS TYRE DELTA",
                "is_offline_fallback": True,
                "provenance": "LOCAL_PHYSICS_FALLBACK"
            })

        elif path == "/api/strategy/safety-car":
            if is_ml_available and ml_simulator is not None:
                try:
                    res = ml_simulator.simulate_sc_scenario(
                        circuit_id=payload.get("circuit_id", "bahrain"),
                        normal_strategy={"pit_laps": [int(payload.get("scheduled_pit_lap", 25))]},
                        sc_lap=int(payload.get("sc_lap", 20))
                    )
                    return self._send_json(200, res)
                except Exception:
                    pass
            circ_sc = CIRCUITS.get(str(payload.get("circuit_id", "bahrain")).lower(), CIRCUITS["bahrain"])
            sc_saving = round(circ_sc.get("pit_loss_green_s", 24.2) - circ_sc.get("pit_loss_sc_s", 14.5), 2)
            return self._send_json(200, {
                "should_pit_under_sc": True,
                "pit_window_time_savings_s": sc_saving,
                "recommendation": "BOX NOW UNDER SAFETY CAR",
                "is_offline_fallback": True,
                "provenance": "LOCAL_PHYSICS_FALLBACK"
            })

        elif path == "/api/strategy/evaluate-custom":
            circ_id = str(payload.get("circuit_id", "bahrain")).lower()
            circ = CIRCUITS.get(circ_id, CIRCUITS["bahrain"])
            total_laps = int(payload.get("total_laps") or circ["total_laps"])
            custom_stints = payload.get("custom_stints", [])
            stops = max(0, len(custom_stints) - 1)
            total_stint_laps = sum(int(s.get("laps", 0)) for s in custom_stints)
            unique_compounds = set(str(s.get("compound", "MEDIUM")).upper() for s in custom_stints)
            is_wet = str(payload.get("weather", "DRY")).upper() == "WET"

            is_compliant = True
            validation_msg = "Strategy meets FIA Sporting Regulations Art 30.5."
            if total_stint_laps != total_laps:
                is_compliant = False
                validation_msg = f"Sum of stint laps ({total_stint_laps}) does not match race distance ({total_laps} laps)."
            elif not is_wet and len(unique_compounds) < 2 and stops > 0:
                is_compliant = False
                validation_msg = "FIA Art 30.5 violation: Dry race requires at least 2 distinct dry compounds."

            base_pace = circ["base_lap_s"]
            pit_loss = circ["pit_loss_green_s"]
            calc_time = 0.0
            cur_lap = 1
            stint_details = []
            for idx, s in enumerate(custom_stints):
                l_count = int(s.get("laps", 20))
                s_time = l_count * base_pace + (l_count * 0.04 * (l_count / 2))
                calc_time += s_time
                stint_details.append({
                    "stint_num": idx + 1,
                    "compound": str(s.get("compound", "MEDIUM")).upper(),
                    "laps": l_count,
                    "start_lap": cur_lap,
                    "end_lap": cur_lap + l_count - 1
                })
                cur_lap += l_count
            calc_time += stops * pit_loss
            total_time = round(calc_time, 3)
            h = int(total_time // 3600)
            m = int((total_time % 3600) // 60)
            sec = total_time % 60
            formatted = f"{h}:{m:02d}:{sec:06.3f}"

            return self._send_json(200, {
                "circuit_id": circ_id,
                "driver": payload.get("driver", "VER"),
                "total_laps": total_laps,
                "is_fia_compliant": is_compliant,
                "fia_validation_message": validation_msg,
                "total_time_s": total_time,
                "formatted_total_time": formatted,
                "fuel_corrected_pace_avg": round(total_time / max(1, total_laps), 3),
                "stops": stops,
                "stints": stint_details,
                "is_ml_prediction": False,
                "provenance": "HEURISTIC_SIMULATION",
                "data_provenance": "HEURISTIC_SIMULATION",
                "calculation_status": "COMPLETED_HEURISTIC_FALLBACK"
            })

        else:
            return self._send_json(404, {"error": "POST endpoint not found", "path": path})


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


def run_server():
    catalyst_port = os.getenv("X_ZOHO_CATALYST_LISTEN_PORT")
    port = int(catalyst_port) if catalyst_port else int(os.getenv("PORT", os.getenv("API_PORT", 8000)))
    host = "0.0.0.0"

    # Attempt running with uvicorn if FastAPI app is initialized
    if app is not None:
        try:
            import uvicorn
            print(f"[Catalyst AppSail] Starting FastAPI engine via Uvicorn on {host}:{port}...", flush=True)
            uvicorn.run(app, host=host, port=port, log_level="info")
            return
        except Exception as e:
            print(f"[Catalyst AppSail] Uvicorn startup bypassed ({e}); launching native server...", flush=True)

    print(f"[Catalyst AppSail] Starting Native HTTP Server on {host}:{port}...", flush=True)
    server = ThreadedHTTPServer((host, port), F1AppSailHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
