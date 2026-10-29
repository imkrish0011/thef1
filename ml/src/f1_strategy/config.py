"""Central configuration and domain constants for F1 Pit Strategy AI."""
from pathlib import Path
import os
from typing import Dict, List, Any

# Base Directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FEATURES_DIR = DATA_DIR / "features"
MODELS_DIR = Path(os.getenv("MODEL_DIR", DATA_DIR / "models"))
MANIFESTS_DIR = DATA_DIR / "manifests"
CACHE_DIR = Path(os.getenv("CACHE_DIR", DATA_DIR / "cache"))

# Ensure directories exist
for p in [DATA_DIR, RAW_DIR, PROCESSED_DIR, FEATURES_DIR, MODELS_DIR, MANIFESTS_DIR, CACHE_DIR]:
    p.mkdir(parents=True, exist_ok=True)

# Seasons configuration (last 6 completed seasons: 2019-2024)
SUPPORTED_SEASONS = [2019, 2020, 2021, 2022, 2023, 2024]
DEFAULT_TRAIN_SEASONS = [2019, 2020, 2021, 2022, 2023]
DEFAULT_TEST_SEASONS = [2024]

# External Data Source URLs
OPENF1_BASE_URL = os.getenv("OPENF1_BASE_URL", "https://api.openf1.org/v1")
JOLPICA_BASE_URL = os.getenv("JOLPICA_BASE_URL", "https://api.jolpi.ca/ergast/f1")
OPENMETEO_ARCHIVE_URL = os.getenv("OPENMETEO_ARCHIVE_URL", "https://archive-api.open-meteo.com/v1/archive")
FASTF1_CACHE_ENABLED = os.getenv("FASTF1_CACHE_ENABLED", "true").lower() in ("true", "1", "yes")

# Tyre compounds and visualization styling
COMPOUNDS = ["SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"]
SLICK_COMPOUNDS = ["SOFT", "MEDIUM", "HARD"]
WET_COMPOUNDS = ["INTERMEDIATE", "WET"]

COMPOUND_COLORS: Dict[str, str] = {
    "SOFT": "#EF4444",         # Red
    "MEDIUM": "#EAB308",       # Yellow
    "HARD": "#F3F4F6",         # White
    "INTERMEDIATE": "#10B981", # Green
    "WET": "#3B82F6",          # Blue
    "UNKNOWN": "#9CA3AF"
}

# Empirical circuit parameters: typical green-flag pit loss, SC pit loss, VSC pit loss, and race laps
# Sources: Historical FIA timing, FastF1 race data benchmarks
CIRCUIT_DATABASE: Dict[str, Dict[str, Any]] = {
    "bahrain": {
        "name": "Bahrain International Circuit",
        "location": "Sakhir",
        "country": "Bahrain",
        "total_laps": 57,
        "pit_loss_green": 24.2,
        "pit_loss_sc": 14.5,
        "pit_loss_vsc": 17.8,
        "base_laptime": 95.5,
        "overtake_difficulty": "medium",
        "degradation_severity": "high",
        "latitude": 26.0325,
        "longitude": 50.5106
    },
    "jeddah": {
        "name": "Jeddah Corniche Circuit",
        "location": "Jeddah",
        "country": "Saudi Arabia",
        "total_laps": 50,
        "pit_loss_green": 21.0,
        "pit_loss_sc": 12.5,
        "pit_loss_vsc": 15.2,
        "base_laptime": 92.0,
        "overtake_difficulty": "medium",
        "degradation_severity": "low",
        "latitude": 21.6319,
        "longitude": 39.1044
    },
    "albert_park": {
        "name": "Albert Park Circuit",
        "location": "Melbourne",
        "country": "Australia",
        "total_laps": 58,
        "pit_loss_green": 20.8,
        "pit_loss_sc": 12.8,
        "pit_loss_vsc": 15.5,
        "base_laptime": 80.5,
        "overtake_difficulty": "high",
        "degradation_severity": "medium",
        "latitude": -37.8497,
        "longitude": 144.968
    },
    "suzuka": {
        "name": "Suzuka International Racing Course",
        "location": "Suzuka",
        "country": "Japan",
        "total_laps": 53,
        "pit_loss_green": 23.5,
        "pit_loss_sc": 13.8,
        "pit_loss_vsc": 17.0,
        "base_laptime": 93.5,
        "overtake_difficulty": "hard",
        "degradation_severity": "high",
        "latitude": 34.8431,
        "longitude": 136.541
    },
    "shanghai": {
        "name": "Shanghai International Circuit",
        "location": "Shanghai",
        "country": "China",
        "total_laps": 56,
        "pit_loss_green": 23.0,
        "pit_loss_sc": 14.0,
        "pit_loss_vsc": 16.8,
        "base_laptime": 97.0,
        "overtake_difficulty": "medium",
        "degradation_severity": "high",
        "latitude": 31.3389,
        "longitude": 121.22
    },
    "miami": {
        "name": "Miami International Autodrome",
        "location": "Miami",
        "country": "USA",
        "total_laps": 57,
        "pit_loss_green": 21.5,
        "pit_loss_sc": 13.0,
        "pit_loss_vsc": 15.8,
        "base_laptime": 90.5,
        "overtake_difficulty": "medium",
        "degradation_severity": "medium",
        "latitude": 25.958,
        "longitude": -80.2389
    },
    "imola": {
        "name": "Autodromo Enzo e Dino Ferrari",
        "location": "Imola",
        "country": "Italy",
        "total_laps": 63,
        "pit_loss_green": 28.5,
        "pit_loss_sc": 17.0,
        "pit_loss_vsc": 21.0,
        "base_laptime": 78.5,
        "overtake_difficulty": "very_hard",
        "degradation_severity": "medium",
        "latitude": 44.3439,
        "longitude": 11.7167
    },
    "monaco": {
        "name": "Circuit de Monaco",
        "location": "Monte Carlo",
        "country": "Monaco",
        "total_laps": 78,
        "pit_loss_green": 22.0,
        "pit_loss_sc": 13.5,
        "pit_loss_vsc": 16.2,
        "base_laptime": 74.0,
        "overtake_difficulty": "impossible",
        "degradation_severity": "very_low",
        "latitude": 43.7347,
        "longitude": 7.4206
    },
    "catalunya": {
        "name": "Circuit de Barcelona-Catalunya",
        "location": "Montmeló",
        "country": "Spain",
        "total_laps": 66,
        "pit_loss_green": 23.2,
        "pit_loss_sc": 14.1,
        "pit_loss_vsc": 17.2,
        "base_laptime": 77.0,
        "overtake_difficulty": "hard",
        "degradation_severity": "high",
        "latitude": 41.57,
        "longitude": 2.2611
    },
    "villeneuve": {
        "name": "Circuit Gilles Villeneuve",
        "location": "Montreal",
        "country": "Canada",
        "total_laps": 70,
        "pit_loss_green": 19.5,
        "pit_loss_sc": 11.5,
        "pit_loss_vsc": 14.2,
        "base_laptime": 74.5,
        "overtake_difficulty": "easy",
        "degradation_severity": "medium",
        "latitude": 45.5,
        "longitude": -73.5228
    },
    "red_bull_ring": {
        "name": "Red Bull Ring",
        "location": "Spielberg",
        "country": "Austria",
        "total_laps": 71,
        "pit_loss_green": 20.2,
        "pit_loss_sc": 12.0,
        "pit_loss_vsc": 14.8,
        "base_laptime": 68.0,
        "overtake_difficulty": "easy",
        "degradation_severity": "medium",
        "latitude": 47.2197,
        "longitude": 14.7647
    },
    "silverstone": {
        "name": "Silverstone Circuit",
        "location": "Silverstone",
        "country": "UK",
        "total_laps": 52,
        "pit_loss_green": 21.8,
        "pit_loss_sc": 13.0,
        "pit_loss_vsc": 16.0,
        "base_laptime": 90.0,
        "overtake_difficulty": "medium",
        "degradation_severity": "high",
        "latitude": 52.0786,
        "longitude": -1.0169
    },
    "hungaroring": {
        "name": "Hungaroring",
        "location": "Budapest",
        "country": "Hungary",
        "total_laps": 70,
        "pit_loss_green": 22.5,
        "pit_loss_sc": 13.2,
        "pit_loss_vsc": 16.4,
        "base_laptime": 79.5,
        "overtake_difficulty": "very_hard",
        "degradation_severity": "medium",
        "latitude": 47.5789,
        "longitude": 19.2486
    },
    "spa": {
        "name": "Circuit de Spa-Francorchamps",
        "location": "Stavelot",
        "country": "Belgium",
        "total_laps": 44,
        "pit_loss_green": 23.5,
        "pit_loss_sc": 14.0,
        "pit_loss_vsc": 17.5,
        "base_laptime": 107.0,
        "overtake_difficulty": "easy",
        "degradation_severity": "medium",
        "latitude": 50.4372,
        "longitude": 5.9714
    },
    "zandvoort": {
        "name": "Circuit Zandvoort",
        "location": "Zandvoort",
        "country": "Netherlands",
        "total_laps": 72,
        "pit_loss_green": 21.5,
        "pit_loss_sc": 12.8,
        "pit_loss_vsc": 15.6,
        "base_laptime": 73.5,
        "overtake_difficulty": "very_hard",
        "degradation_severity": "high",
        "latitude": 52.3888,
        "longitude": 4.5409
    },
    "monza": {
        "name": "Autodromo Nazionale Monza",
        "location": "Monza",
        "country": "Italy",
        "total_laps": 53,
        "pit_loss_green": 24.5,
        "pit_loss_sc": 14.5,
        "pit_loss_vsc": 18.0,
        "base_laptime": 82.5,
        "overtake_difficulty": "easy",
        "degradation_severity": "low",
        "latitude": 45.6156,
        "longitude": 9.2811
    },
    "marina_bay": {
        "name": "Marina Bay Street Circuit",
        "location": "Singapore",
        "country": "Singapore",
        "total_laps": 62,
        "pit_loss_green": 27.5,
        "pit_loss_sc": 16.5,
        "pit_loss_vsc": 20.5,
        "base_laptime": 95.0,
        "overtake_difficulty": "very_hard",
        "degradation_severity": "high",
        "latitude": 1.2914,
        "longitude": 103.864
    },
    "americas": {
        "name": "Circuit of the Americas",
        "location": "Austin",
        "country": "USA",
        "total_laps": 56,
        "pit_loss_green": 22.0,
        "pit_loss_sc": 13.2,
        "pit_loss_vsc": 16.2,
        "base_laptime": 97.5,
        "overtake_difficulty": "medium",
        "degradation_severity": "high",
        "latitude": 30.1328,
        "longitude": -97.6411
    },
    "rodriguez": {
        "name": "Autódromo Hermanos Rodríguez",
        "location": "Mexico City",
        "country": "Mexico",
        "total_laps": 71,
        "pit_loss_green": 23.0,
        "pit_loss_sc": 13.8,
        "pit_loss_vsc": 17.0,
        "base_laptime": 80.5,
        "overtake_difficulty": "medium",
        "degradation_severity": "medium",
        "latitude": 19.4042,
        "longitude": -99.0907
    },
    "interlagos": {
        "name": "Autódromo José Carlos Pace",
        "location": "São Paulo",
        "country": "Brazil",
        "total_laps": 71,
        "pit_loss_green": 21.0,
        "pit_loss_sc": 12.5,
        "pit_loss_vsc": 15.5,
        "base_laptime": 73.0,
        "overtake_difficulty": "easy",
        "degradation_severity": "high",
        "latitude": -23.7036,
        "longitude": -46.6997
    },
    "yas_marina": {
        "name": "Yas Marina Circuit",
        "location": "Abu Dhabi",
        "country": "UAE",
        "total_laps": 58,
        "pit_loss_green": 22.2,
        "pit_loss_sc": 13.2,
        "pit_loss_vsc": 16.2,
        "base_laptime": 87.0,
        "overtake_difficulty": "medium",
        "degradation_severity": "medium",
        "latitude": 24.4672,
        "longitude": 54.6031
    }
}

# FIA Tyre Rules:
# Dry races require using at least two different dry compounds.
# Wet races suspend the 2-compound requirement.
MINIMUM_SLICK_COMPOUNDS_PER_DRY_RACE = 2
TYRE_CHANGE_STATIONARY_BENCHMARK_SEC = 2.8 # Standard crew stationary benchmark
