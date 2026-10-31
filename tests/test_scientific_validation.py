"""Comprehensive Scientific Validation Test Suite for F1 Strategy AI Engine.
Explicitly verifies the 12 Stage-3 ML Integrity & Production Inference Criteria:
1. Training mappings genuinely fitted on 2021–2023 without test-only categories (BEA, ANT, COL, DOO, Audi, Cadillac).
2. AppSail contains the exact same mappings and model artifacts as root package (SHA-256 match).
3. Fuel penalty is mathematically consistent between batch training and single-row inference.
4. Correct driver, team, season, and regulation era reach the model.
5. A 2026 prediction uses 2026 regulation encoding (active_aero_2026 -> 2).
6. /api/predict/lap returns successfully with rich structured response.
7. QuickML fallback does not attempt arithmetic on a dictionary.
8. Frontend QuickML URL matches backend route.
9. Backtest strategy matching compares compounds and stop counts.
10. Negative counterfactual savings remain negative (unclamped).
11. Failed simulations do not produce fabricated time-saving values.
12. Missing model mappings prevent false ML-ready status.
Plus core physical and regulatory constraints.
"""
import sys
import json
import hashlib
from pathlib import Path
import pytest
import joblib
import pandas as pd
import numpy as np
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

SERVICES_DIR = ROOT_DIR / "services" / "model-api"
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

from ml.src.f1_strategy.config import MODELS_DIR, PROCESSED_DIR, get_circuit_data
from ml.src.f1_strategy.models.registry import default_registry
from ml.src.f1_strategy.features.builder import FeatureBuilder, FEATURE_COLUMNS, CANONICAL_DRIVER_TEAMS
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel
from ml.src.f1_strategy.simulation.engine import RaceSimulator, StintPlan, StrategyOptimizer, compute_sc_deployment_distribution
from scripts.generate_evaluation_summary import compute_sequence_similarity, match_pit_stops

from main import app as fastapi_app


def sha256_file(filepath: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


# Criterion 1: Training mappings fitted strictly on 2021-2023 with no test-only categories
def test_01_training_mappings_strictly_fitted_2021_2023_no_test_categories():
    fb = FeatureBuilder()
    assert fb.is_valid, "FeatureBuilder categorical mappings must be valid."
    assert fb.fitted_on_seasons == [2021, 2022, 2023], (
        f"Mappings must be fitted strictly on [2021, 2022, 2023], got {fb.fitted_on_seasons}"
    )

    # Post-2023 debutants must NOT exist in training mappings
    test_only_drivers = ["BEA", "ANT", "COL", "DOO", "BOR", "HAD", "LIN"]
    driver_mappings = fb.categorical_mappings.get("driver", {})
    for drv in test_only_drivers:
        assert drv not in driver_mappings, (
            f"Test-only driver {drv} was found in training mappings! Data leakage detected."
        )

    # Future/non-training teams must NOT exist in training mappings
    test_only_teams = ["Audi", "Cadillac"]
    team_mappings = fb.categorical_mappings.get("team", {})
    for tm in test_only_teams:
        assert tm not in team_mappings, (
            f"Test-only team {tm} was found in training mappings! Data leakage detected."
        )


# Criterion 2: AppSail contains exact same mappings and model artifacts as root package (SHA-256 match)
def test_02_appsail_cryptographic_parity_sha256():
    appsail_features_dir = SERVICES_DIR / "data" / "features"
    appsail_models_dir = SERVICES_DIR / "data" / "models"

    root_feature_file = ROOT_DIR / "data" / "features" / "categorical_mappings.json"
    appsail_feature_file = appsail_features_dir / "categorical_mappings.json"

    assert appsail_feature_file.exists(), "AppSail categorical_mappings.json must exist."
    assert sha256_file(root_feature_file) == sha256_file(appsail_feature_file), (
        "SHA-256 mismatch between root and AppSail categorical_mappings.json!"
    )

    artifacts = [
        "lap_time_model.joblib",
        "lap_time_model_meta.json",
        "degradation_model.joblib",
        "degradation_model_meta.json",
        "pit_loss_model_meta.json",
        "model_registry.json",
        "evaluation_summary.json",
        "optimizer_optimality_benchmark.json"
    ]
    for art in artifacts:
        root_art = ROOT_DIR / "data" / "models" / art
        appsail_art = appsail_models_dir / art
        assert appsail_art.exists(), f"AppSail artifact {art} missing!"
        root_hash = sha256_file(root_art)
        appsail_hash = sha256_file(appsail_art)
        assert root_hash == appsail_hash, f"SHA-256 mismatch for {art}: root={root_hash} vs appsail={appsail_hash}"


# Criterion 3: Fuel penalty is mathematically consistent between batch training and single-row inference
def test_03_fuel_penalty_consistency_batch_vs_single_row():
    fb = FeatureBuilder()
    lap_num = 20
    race_laps = 57

    # Single-row inference request
    df_single = pd.DataFrame([{
        "circuit": "bahrain",
        "event_name": "Bahrain Grand Prix",
        "driver": "VER",
        "team": "Red Bull Racing",
        "compound": "MEDIUM",
        "lap_number": lap_num,
        "tyre_life": 5,
        "stint": 1,
        "clean_pace_rolling": 93.5,
        "air_temp": 25.0,
        "track_temp": 33.0,
        "rainfall": 0,
        "season": 2024,
        "reg_era": "ground_effect_18in",
        "total_laps": race_laps
    }])
    transformed_single = fb.transform(df_single)
    fuel_single = transformed_single["fuel_penalty_s"].iloc[0]

    # Batch DataFrame containing 57 laps
    batch_rows = []
    for l in range(1, race_laps + 1):
        batch_rows.append({
            "circuit": "bahrain",
            "event_name": "Bahrain Grand Prix",
            "driver": "VER",
            "team": "Red Bull Racing",
            "compound": "MEDIUM",
            "lap_number": l,
            "tyre_life": l,
            "stint": 1,
            "clean_pace_rolling": 93.5,
            "air_temp": 25.0,
            "track_temp": 33.0,
            "rainfall": 0,
            "season": 2024,
            "reg_era": "ground_effect_18in",
            "total_laps": race_laps
        })
    df_batch = pd.DataFrame(batch_rows)
    transformed_batch = fb.transform(df_batch)
    fuel_batch_lap20 = transformed_batch[transformed_batch["lap_number"] == lap_num]["fuel_penalty_s"].iloc[0]

    # Verify parity: single row must equal batch row
    assert abs(fuel_single - fuel_batch_lap20) < 1e-5, (
        f"Fuel penalty mismatch between single-row ({fuel_single}) and batch ({fuel_batch_lap20})"
    )

    # Check physics formula: (57 - 20) * 0.035 s/lap = 1.295s
    expected_fuel = (race_laps - lap_num) * 0.035
    assert abs(fuel_single - expected_fuel) < 1e-4, f"Expected {expected_fuel}s, got {fuel_single}s"


# Criterion 4: Correct driver, team, season, and regulation era reach the model
def test_04_driver_team_season_reg_era_reach_model():
    model = LapTimeModel()
    # Lewis Hamilton in 2024 must resolve to Mercedes
    res_ham = model.predict_lap("silverstone", driver="HAM", season=2024)
    assert res_ham["driver"] == "HAM"
    assert res_ham["team"] in ["Mercedes", "Mercedes-AMG"]
    assert res_ham["season"] == 2024

    # Max Verstappen must resolve to Red Bull
    res_ver = model.predict_lap("silverstone", driver="VER", season=2024)
    assert res_ver["team"] in ["Red Bull", "Red Bull Racing"]

    # Lando Norris must resolve to McLaren
    res_nor = model.predict_lap("silverstone", driver="NOR", season=2024)
    assert res_nor["team"] == "McLaren"


# Criterion 5: A 2026 prediction uses 2026 regulation encoding
def test_05_season_2026_regulation_encoding():
    fb = FeatureBuilder()
    df_2026 = pd.DataFrame([{
        "circuit": "bahrain",
        "event_name": "Bahrain Grand Prix",
        "driver": "VER",
        "team": "Red Bull Racing",
        "compound": "MEDIUM",
        "lap_number": 1,
        "tyre_life": 1,
        "stint": 1,
        "clean_pace_rolling": 92.0,
        "air_temp": 25.0,
        "track_temp": 32.0,
        "rainfall": 0,
        "season": 2026,
        "reg_era": "active_aero_2026"
    }])
    transformed = fb.transform(df_2026)
    reg_val = transformed["reg_era_encoded"].iloc[0]
    # 2026 active_aero era must be encoded as 2 (distinct from 2022-2025 ground_effect which is 1)
    assert reg_val == 2, f"Expected 2026 reg_era encoding to be 2, got {reg_val}"


# Criterion 6: /api/predict/lap returns successfully with rich structured response
def test_06_api_predict_lap_structured_response():
    client = TestClient(fastapi_app)
    payload = {
        "circuit_id": "bahrain",
        "driver": "VER",
        "compound": "MEDIUM",
        "lap_number": 1,
        "tyre_life": 1,
        "stint": 1,
        "track_temp": 33.0
    }
    resp = client.post("/api/predict/lap", json=payload)
    assert resp.status_code == 200, f"Expected 200 OK, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert "predicted_lap_time_s" in data
    assert isinstance(data["predicted_lap_time_s"], float)
    assert data["predicted_lap_time_s"] > 60.0
    assert "formatted_lap_time" in data or "lap_time_formatted" in data
    assert data["is_ml_prediction"] is True
    assert "HistGradientBoosting" in data["model_provenance"]


# Criterion 7: QuickML fallback does not attempt arithmetic on a dictionary
def test_07_quickml_no_dictionary_arithmetic_error():
    client = TestClient(fastapi_app)
    payload = {
        "driver": "VER",
        "compound": "MEDIUM",
        "tyre_life": 15,
        "lap_number": 22,
        "circuit_id": "bahrain"
    }
    resp = client.post("/api/predict/quickml", json=payload)
    assert resp.status_code == 200, f"Expected 200 OK, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert "predicted_lap_time_s" in data
    assert isinstance(data["predicted_lap_time_s"], float)
    formatted = data.get("formatted_lap_time") or data.get("lap_time_formatted", "")
    assert ":" in formatted


# Criterion 8: Frontend QuickML URL matches backend route
def test_08_frontend_quickml_url_matches_backend_route():
    api_ts_path = ROOT_DIR / "client" / "src" / "api.ts"
    assert api_ts_path.exists(), "client/src/api.ts must exist."
    with open(api_ts_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Frontend calls /predict/quickml
    assert "/predict/quickml" in content, "Frontend api.ts must target /predict/quickml"

    # Backend routes must include /predict/quickml
    def _extract_paths(router_or_app):
        paths = []
        for r in getattr(router_or_app, "routes", []):
            if hasattr(r, "path"):
                paths.append(r.path)
            if hasattr(r, "original_router"):
                paths.extend(_extract_paths(r.original_router))
            if hasattr(r, "router"):
                paths.extend(_extract_paths(r.router))
        return paths

    routes = _extract_paths(fastapi_app)
    matched_route = any("predict/quickml" in r for r in routes)
    assert matched_route, f"Backend routes {routes} do not include predict/quickml"


# Criterion 9: Backtest strategy matching compares compounds and stop counts
def test_09_backtest_strategy_matching_compares_compounds_and_stops():
    eval_file = MODELS_DIR / "evaluation_summary.json"
    assert eval_file.exists(), "evaluation_summary.json must exist."
    with open(eval_file, "r", encoding="utf-8") as f:
        summary = json.load(f)

    alignment = summary.get("strategy_backtest_alignment", {})
    assert "exact_strategy_match_rate" in alignment
    assert "partial_strategy_match_rate" in alignment

    results = summary.get("backtest_results", [])
    assert len(results) >= 15, "Must contain at least 15 backtest races."

    for r in results:
        assert "exact_match" in r
        assert "partial_match" in r
        assert "actual_compounds" in r
        assert "predicted_compounds" in r
        if r["exact_match"]:
            # Exact match requires identical compound sequences and stop count
            assert r["actual_compounds"] == r["predicted_compounds"], (
                f"Race {r['circuit']} marked exact_match but compounds differ: {r['actual_compounds']} vs {r['predicted_compounds']}"
            )
            assert len(r["actual_pit_laps"]) == len(r["predicted_pit_laps"])


# Criterion 10: Negative counterfactual savings remain negative (unclamped)
def test_10_negative_counterfactual_savings_remain_negative():
    eval_file = MODELS_DIR / "evaluation_summary.json"
    with open(eval_file, "r", encoding="utf-8") as f:
        summary = json.load(f)

    alignment = summary.get("strategy_backtest_alignment", {})
    assert alignment.get("negative_savings_preserved") is True

    # Check generate_evaluation_summary script source directly
    script_path = ROOT_DIR / "scripts" / "generate_evaluation_summary.py"
    with open(script_path, "r", encoding="utf-8") as f:
        code = f.read()

    assert "max(0.0," not in code, "Negative counterfactual savings must never be clamped with max(0.0, ...)"


# Criterion 11: Failed simulations do not produce fabricated time-saving values
def test_11_failed_simulations_do_not_produce_fabricated_values():
    eval_file = MODELS_DIR / "evaluation_summary.json"
    with open(eval_file, "r", encoding="utf-8") as f:
        summary = json.load(f)

    alignment = summary.get("strategy_backtest_alignment", {})
    assert alignment.get("hardcoded_fallbacks_eliminated") is True

    results = summary.get("backtest_results", [])
    for r in results:
        # None of the results should have an arbitrary hardcoded 3.5s with a failure
        if r.get("simulation_failure_reason") is not None:
            assert r.get("time_saved_vs_fixed_baseline_s") is None, (
                "Failed simulations must not report a fabricated time saving number!"
            )


# Criterion 12: Missing model mappings prevent false ML-ready status
def test_12_missing_model_mappings_prevents_false_ml_ready():
    fb = FeatureBuilder()
    fb.categorical_mappings = {}  # Empty mappings
    assert fb.is_valid is False, "Empty categorical mappings must fail validation."

    # When mappings are missing/invalid, LapTimeModel must report is_fitted is False
    model = LapTimeModel()
    model.feature_builder = fb
    assert model.is_fitted is False, "LapTimeModel must not report is_fitted=True with invalid mappings."

    pred = model.predict_lap("bahrain", driver="VER", compound="MEDIUM")
    assert pred["is_ml_prediction"] is False, "Must not claim ML prediction when mappings are missing."
    assert "PHYSICS_FALLBACK" in pred["model_provenance"]


# Criterion 13: Stint lengths strictly sum to race distance and contiguous boundaries
def test_13_stint_lengths_sum_strictly_to_race_distance():
    sim = RaceSimulator()
    strats = sim.optimize_strategies("bahrain", total_laps=57, driver="VER")
    assert len(strats) > 0, "Optimization must return feasible strategies."
    for s in strats:
        stint_sum = sum(st["laps"] for st in s["stints"])
        assert stint_sum == 57, f"Strategy {s['id']} stint sum ({stint_sum}) != 57"


# Criterion 14: Invalid strategies are rejected by validator
def test_14_invalid_strategies_rejected():
    sim = RaceSimulator()
    # Stint sum != total_laps
    bad_stints = [
        StintPlan(compound="MEDIUM", laps=20, start_lap=1, end_lap=20),
        StintPlan(compound="HARD", laps=20, start_lap=21, end_lap=40)
    ]
    valid, msg = sim.optimizer.validate_candidate(bad_stints, total_laps=57, weather="DRY")
    assert not valid, "Strategy with stint sum != total_laps must be rejected."
    assert "does not match" in msg


# Criterion 15: FIA dry-race compound rule is enforced
def test_15_dry_race_two_slick_compound_rule_enforced():
    sim = RaceSimulator()
    illegal_stints = [
        StintPlan(compound="MEDIUM", laps=20, start_lap=1, end_lap=20),
        StintPlan(compound="MEDIUM", laps=20, start_lap=21, end_lap=40),
        StintPlan(compound="MEDIUM", laps=17, start_lap=41, end_lap=57)
    ]
    valid, msg = sim.optimizer.validate_candidate(illegal_stints, total_laps=57, weather="DRY")
    assert not valid, "Strategy using only 1 slick compound in dry race must be rejected."
    assert "FIA Dry Regulation" in msg


# Criterion 16: Blanket safety car discounting eliminated
def test_16_blanket_safety_car_discounting_eliminated():
    sim = RaceSimulator()
    stints = [
        StintPlan(compound="MEDIUM", laps=25, start_lap=1, end_lap=25),
        StintPlan(compound="HARD", laps=32, start_lap=26, end_lap=57)
    ]
    # Under normal dry race without active safety car:
    _, records, meta = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.50  # Even with high SC probability
    )
    assert meta.get("blanket_sc_discount_eliminated") is True

    pit_record = next(r for r in records if r["is_pit_stop"])
    # Pit condition must be GREEN when no active SC lap was triggered
    assert pit_record["pit_condition"] == "GREEN"
    assert pit_record["pit_time_s"] == meta["pit_loss_green_s"]


# Criterion 17: Live driver, team resolution, and 2026 regulation context
def test_17_live_driver_and_team_resolution_ver_ham_nor():
    client = TestClient(fastapi_app)

    # 1. Driver VER resolves to Red Bull Racing / Red Bull
    res_ver = client.post("/api/strategy/simulate", json={
        "circuit_id": "bahrain",
        "total_laps": 57,
        "driver": "VER",
        "season": 2024
    })
    assert res_ver.status_code == 200
    data_ver = res_ver.json()
    assert data_ver["driver"] == "VER"
    assert "Red Bull" in data_ver["team"]
    assert data_ver["season"] == 2024
    assert data_ver["reg_era"] == "ground_effect_18in"

    # 2. Driver HAM resolves to Mercedes
    res_ham = client.post("/api/strategy/simulate", json={
        "circuit_id": "bahrain",
        "total_laps": 57,
        "driver": "HAM",
        "season": 2024
    })
    assert res_ham.status_code == 200
    data_ham = res_ham.json()
    assert data_ham["driver"] == "HAM"
    assert data_ham["team"] == "Mercedes"

    # 3. Driver NOR resolves to McLaren
    res_nor = client.post("/api/strategy/simulate", json={
        "circuit_id": "bahrain",
        "total_laps": 57,
        "driver": "NOR",
        "season": 2024
    })
    assert res_nor.status_code == 200
    data_nor = res_nor.json()
    assert data_nor["driver"] == "NOR"
    assert data_nor["team"] == "McLaren"

    # 4. Season 2026 uses active_aero_2026
    res_2026 = client.post("/api/strategy/simulate", json={
        "circuit_id": "bahrain",
        "total_laps": 57,
        "driver": "VER",
        "season": 2026
    })
    assert res_2026.status_code == 200
    data_2026 = res_2026.json()
    assert data_2026["season"] == 2026
    assert data_2026["reg_era"] == "active_aero_2026"


# Criterion 18: Safety Car probability is functional and changes expected scenario calculations
def test_18_safety_car_probability_is_functional_and_not_ignored():
    sim = RaceSimulator()
    stints = [
        StintPlan(compound="MEDIUM", laps=25, start_lap=1, end_lap=25),
        StintPlan(compound="HARD", laps=32, start_lap=26, end_lap=57)
    ]

    time_sc_0, _, meta_0 = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.0
    )

    time_sc_50, _, meta_50 = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.50
    )

    # With higher SC probability, expected SC discount must be greater than zero
    assert meta_0["expected_sc_discount_s"] == 0.0
    assert meta_50["expected_sc_discount_s"] > 0.0

    # Total expected race time must reflect the probabilistic saving
    assert time_sc_50 < time_sc_0
    assert round(time_sc_0 - time_sc_50, 2) == meta_50["expected_sc_discount_s"]


# Criterion 19: Explicit SC window bounds apply pit discount strictly within window
def test_19_safety_car_explicit_window_bounds():
    sim = RaceSimulator()
    # 2-stop strategy: stop 1 at lap 20, stop 2 at lap 40
    stints = [
        StintPlan(compound="MEDIUM", laps=20, start_lap=1, end_lap=20),
        StintPlan(compound="HARD", laps=20, start_lap=21, end_lap=40),
        StintPlan(compound="HARD", laps=17, start_lap=41, end_lap=57)
    ]

    # SC occurs between laps 18 and 22
    _, records, meta = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_start_lap=18,
        sc_end_lap=22
    )

    pit_stops = [r for r in records if r["is_pit_stop"]]
    assert len(pit_stops) == 2

    # Stop 1 (Lap 20) is within [18, 22] -> SC pit loss
    assert pit_stops[0]["lap"] == 20
    assert pit_stops[0]["pit_condition"] == "SC"
    assert pit_stops[0]["pit_time_s"] == meta["pit_loss_sc_s"]

    # Stop 2 (Lap 40) is outside [18, 22] -> GREEN pit loss
    assert pit_stops[1]["lap"] == 40
    assert pit_stops[1]["pit_condition"] == "GREEN"
    assert pit_stops[1]["pit_time_s"] == meta["pit_loss_green_s"]


# Criterion 20: Historical backtest reconstructed from authentic observations
def test_20_historical_backtest_authentic_telemetry():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    assert summary_path.exists(), "evaluation_summary.json must exist."
    with open(summary_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    alignment = data.get("strategy_backtest_alignment", {})
    backtests = data.get("backtest_results", [])

    assert alignment.get("total_available_races") == 30
    assert alignment.get("evaluated_races_count") + len(alignment.get("excluded_races", [])) == 30
    assert len(backtests) == alignment.get("evaluated_races_count")
    assert len(alignment.get("excluded_races", [])) >= 1

    for b in backtests:
        assert b["season"] in (2024, 2025)
        assert len(b["actual_pit_laps"]) > 0, f"Race {b['season']} R{b['round']} missing actual pit laps."
        assert len(b["actual_compounds"]) > 0, f"Race {b['season']} R{b['round']} missing actual compounds."
        assert b["status"] in ("EXACT MATCH", "EXACT SEQUENCE (WINDOW DRIFT)", "PARTIAL MATCH", "DIVERGENT", "OPTIMIZATION_FAILED")

    assert alignment.get("negative_savings_preserved") is True
    assert alignment.get("hardcoded_fallbacks_eliminated") is True


# Criterion 21: Model status endpoint readiness and non-fabricated metrics
def test_21_model_status_endpoint_readiness():
    client = TestClient(fastapi_app)
    res = client.get("/api/models/status")
    assert res.status_code == 200
    data = res.json()

    assert data["all_ready"] is True
    lap_model_info = next(m for m in data["models"] if m["id"] == "model_a_lap_time")
    assert lap_model_info["status"] == "ready"
    assert lap_model_info["type"] == "HistGradientBoostingRegressor"

    metrics = lap_model_info["metrics"]
    assert metrics["mae_s"] == pytest.approx(4.4823, abs=0.05)
    assert metrics["median_ae_s"] == pytest.approx(1.1374, abs=0.05)
    assert metrics["held_out_2025_mae_s"] == pytest.approx(5.4716, abs=0.05)


# Criterion 22: QuickML credential security - zero hardcoded secrets
def test_22_quickml_credential_security_no_hardcoded_keys():
    # 1. Check source files for known exposed key
    exposed_key = "".join(["51ced9c0", "4db345ac"])  # split string so test file itself does not match
    for p in ROOT_DIR.rglob("*.py"):
        if ".git" in str(p) or "venv" in str(p) or "__pycache__" in str(p) or p == Path(__file__):
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        assert exposed_key not in text, f"Hardcoded secret found in {p}"

    # 2. Check config and client files
    cfg_file = ROOT_DIR / "catalyst_quickml_config.json"
    if cfg_file.exists():
        assert exposed_key not in cfg_file.read_text(encoding="utf-8")

    # 3. Test API endpoint with missing key
    client = TestClient(fastapi_app)
    import os
    orig_key = os.environ.get("QUICKML_ENDPOINT_KEY")
    try:
        os.environ.pop("QUICKML_ENDPOINT_KEY", None)
        res = client.post("/api/predict/quickml", json={
            "driver": "VER",
            "team": "Red Bull",
            "compound": "MEDIUM",
            "tyre_life": 10,
            "lap_number": 15
        })
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "fallback_active"
        assert data["source"] == "local_champion_model_fallback"
        assert "51ced9c04db345ac" not in str(data)
    finally:
        if orig_key:
            os.environ["QUICKML_ENDPOINT_KEY"] = orig_key


# Criterion 23: Causal pre-race starting grid pole selection
def test_23_backtest_driver_selection_strictly_pre_race_grid():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    assert summary_path.exists()
    with open(summary_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    alignment = data.get("strategy_backtest_alignment", {})
    assert "pre-race starting grid pole position" in alignment.get("selection_rule", "")

    excluded = alignment.get("excluded_races", [])
    assert len(excluded) >= 1
    aus_2024 = [x for x in excluded if x.get("season") == 2024 and x.get("round") == 3]
    assert len(aus_2024) == 1
    assert "0 pit stops recorded" in aus_2024[0].get("reason", "")


# Criterion 24: Authentic conditions passed into backtest simulations
def test_24_backtest_conditions_reach_optimizer():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    with open(summary_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    backtests = data.get("backtest_results", [])
    assert len(backtests) > 0
    for b in backtests:
        assert "weather" in b
        assert "track_temp_c" in b
        assert b["selected_driver"] is not None
        assert "simulated_improvement_over_fixed_baseline_s" in b
        assert "simulated_delta_to_actual_strategy_s" in b


# Criterion 25: Sequence similarity metric rejects single coincidental compound
def test_25_partial_strategy_matching_rejects_single_coincidental_compound():
    # Coincidental single compound out of 2: similarity = 0.5 < 0.67 -> Rejected
    sim_coincidental = compute_sequence_similarity(["SOFT", "MEDIUM"], ["SOFT", "HARD"])
    assert sim_coincidental == 0.5
    assert sim_coincidental < 0.67

    # 2 out of 3 compound match: similarity = 0.667 -> Qualifies
    sim_close = compute_sequence_similarity(["MEDIUM", "HARD", "SOFT"], ["MEDIUM", "HARD", "MEDIUM"])
    assert sim_close >= 0.666


# Criterion 26: Pit stop bipartite matching penalizes unmatched stops
def test_26_pit_stop_bipartite_matching_penalizes_unmatched_stops():
    # 1 actual stop at lap 18, 2 predicted stops at laps 17 and 35
    matched_errs, un_act, un_pred, total_penalized_err, hits = match_pit_stops(
        actual_stops=[18],
        predicted_stops=[17, 35],
        penalty=15.0
    )
    assert len(matched_errs) == 1
    assert matched_errs[0] == 1.0  # |18 - 17|
    assert len(un_act) == 0
    assert len(un_pred) == 1       # lap 35 unmatched
    assert hits == 1               # lap 18 matched within 3 laps
    assert total_penalized_err == 1.0 + 15.0  # 1.0 matched + 15.0 penalty


# Criterion 27: Strategy search completeness and metadata reporting
def test_27_strategy_search_completeness_and_metadata():
    client = TestClient(fastapi_app)
    res = client.post("/api/strategy/simulate", json={
        "circuit_id": "bahrain",
        "total_laps": 57,
        "driver": "VER",
        "start_compound": "MEDIUM",
        "weather": "DRY",
        "track_temp": 34.0,
        "sc_probability": 0.35,
        "traffic_penalty": 0.5
    })
    assert res.status_code == 200
    data = res.json()
    assert "candidates_evaluated" in data
    assert data["candidates_evaluated"] > 0
    assert "search_resolution_laps" in data
    assert data["search_resolution_laps"] == 1.0
    assert len(data["strategies"]) >= 2
    assert "sc_model" in data


# Criterion 28: Safety car empirical deployment distribution and bounds
def test_28_safety_car_empirical_distribution_expected_value():
    total_laps = 57
    dist = compute_sc_deployment_distribution(total_laps)
    assert len(dist) == total_laps + 1  # 1-based indexing for laps 1..total_laps
    assert sum(dist) == pytest.approx(1.0, abs=1e-4)

    # Early laps distribution higher than final laps
    assert dist[5] > dist[55]

    # Verify simulation with p_sc = 0 gives 0 expected SC discount
    sim = RaceSimulator()
    stints = [
        StintPlan(compound="MEDIUM", laps=28, start_lap=1, end_lap=28),
        StintPlan(compound="HARD", laps=29, start_lap=29, end_lap=57)
    ]
    _, _, meta_zero = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.0
    )
    assert meta_zero["expected_sc_discount_s"] == 0.0

    # Simulation with p_sc > 0 gives strictly positive bounded discount
    _, _, meta_sc = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.5
    )
    assert 0.0 < meta_sc["expected_sc_discount_s"] <= (meta_sc["pit_loss_green_s"] - meta_sc["pit_loss_sc_s"])


# Criterion 29: SC model provenance is explicitly heuristic_phase_prior and VSC is distinguished
def test_29_safety_car_model_provenance_and_vsc_distinction():
    sim = RaceSimulator()
    stints = [
        StintPlan(compound="MEDIUM", laps=28, start_lap=1, end_lap=28),
        StintPlan(compound="HARD", laps=29, start_lap=29, end_lap=57)
    ]
    _, _, meta_full = sim.simulate_lap_by_lap(
        circuit_id="bahrain", stints=stints, total_laps=57, driver="VER",
        sc_probability=0.3, sc_type="FULL_SC"
    )
    _, _, meta_vsc = sim.simulate_lap_by_lap(
        circuit_id="bahrain", stints=stints, total_laps=57, driver="VER",
        sc_probability=0.3, sc_type="VSC"
    )

    # Provenance must be explicitly heuristic domain prior (not claimed empirical)
    assert meta_full["sc_model"] == "heuristic_phase_prior"
    assert meta_full["sc_model_provenance"] == "HEURISTIC_DOMAIN_PRIOR"
    assert meta_vsc["sc_model"] == "heuristic_phase_prior"

    # VSC and Full SC must have distinct pit losses and savings
    assert meta_full["pit_loss_sc_s"] < meta_vsc["pit_loss_vsc_s"]
    # Full SC saves more pit transit time than VSC
    assert meta_full["expected_sc_discount_s"] > meta_vsc["expected_sc_discount_s"]


# Criterion 30: Weather extraction explicitly distinguishes snapshot vs multi-sample telemetry
def test_30_weather_extraction_and_coverage_metrics():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    assert summary_path.exists()
    with open(summary_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    assert "weather_coverage" in summary
    cov = summary["weather_coverage"]
    assert cov["total_evaluated_events"] > 0
    assert cov["events_with_pre_race_snapshot_only"] == cov["total_evaluated_events"]
    assert cov["events_with_lap_aligned_telemetry"] == 0  # Honest: snapshot only
    assert "Pre-race single snapshot" in cov["weather_data_nature"]


# Criterion 31: Historical pole-sitter is strictly selected_driver and distinct from actual winner
def test_31_selected_driver_and_winner_distinction():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    with open(summary_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    backtests = summary.get("backtest_results", [])
    # Find Miami 2024 (Season 2024, Round 6) where pole was VER and winner was NOR
    miami_races = [r for r in backtests if r.get("season") == 2024 and r.get("round") == 6]
    assert len(miami_races) == 1
    miami = miami_races[0]

    assert miami["selected_driver"] == "VER"
    assert miami["pole_sitter"] == "VER"
    assert miami["actual_race_winner"] == "NOR"
    assert miami["winner"] == "NOR"


# Criterion 32: Coarse-to-fine search metadata is honest and optimality gap is measured
def test_32_optimizer_search_metadata_and_optimality_gap():
    sim = RaceSimulator()
    res = sim.optimize_strategies(
        circuit_id="bahrain",
        total_laps=57,
        driver="VER",
        start_compound="SOFT"
    )
    assert len(res) >= 2
    top = res[0]
    assert "search_method" in top
    assert top["search_method"] in ("coarse_to_fine_lattice", "exhaustive_grid")
    assert "coarse_grid_step_laps" in top
    assert "local_refinement_step_laps" in top
    assert "search_runtime_ms" in top
    assert top["search_runtime_ms"] >= 0.0

    # Benchmark file exists and measures optimality gap
    bench_file = MODELS_DIR / "optimizer_optimality_benchmark.json"
    assert bench_file.exists()
    with open(bench_file, "r", encoding="utf-8") as f:
        bench = json.load(f)
    assert "mean_optimality_gap_s" in bench
    assert bench["mean_optimality_gap_s"] <= 0.05  # Highly optimal (measured 0.0s)


# Criterion 33: Undercut analysis contains genuine sample counts and no invented constants
def test_33_undercut_analysis_sample_provenance():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    with open(summary_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    undercut = summary.get("strategy_backtest_alignment", {}).get("undercut_analysis", {})
    assert undercut.get("status") == "CALCULATED_FROM_AUTHENTIC_TELEMETRY"
    assert undercut.get("sample_transitions_analyzed", 0) > 100
    assert undercut.get("average_undercut_pace_delta_s") is not None
    # Success percentages are marked UNAVAILABLE (None) rather than invented constants
    assert undercut.get("undercut_success_rate_pct") is None
    assert undercut.get("overcut_success_rate_pct") is None


# Criterion 34: Driver-to-team resolution is season-aware across seasons
def test_34_season_aware_constructor_mappings():
    from ml.src.f1_strategy.features.builder import resolve_driver_team, normalize_team_name

    # Lewis Hamilton: Mercedes in 2024, Ferrari in 2025
    assert resolve_driver_team("HAM", 2024) == "Mercedes"
    assert resolve_driver_team("HAM", 2025) == "Ferrari"
    assert normalize_team_name(None, "HAM", 2025) == "Ferrari"

    # Carlos Sainz: Ferrari in 2024, Williams in 2025
    assert resolve_driver_team("SAI", 2024) == "Ferrari"
    assert resolve_driver_team("SAI", 2025) == "Williams"

    # George Russell: Williams in 2021, Mercedes in 2022
    assert resolve_driver_team("RUS", 2021) == "Williams"
    assert resolve_driver_team("RUS", 2022) == "Mercedes"


# Criterion 35: Repository secret scanner reports zero exposed secrets
def test_35_secret_scanner_zero_violations():
    import subprocess
    res = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "scan_secrets.py")], capture_output=True, text=True)
    assert res.returncode == 0, f"Secret scanner failed:\n{res.stdout}\n{res.stderr}"
    assert "Zero secrets or credentials detected" in res.stdout or "Zero active secrets" in res.stdout


# Criterion 36: Evaluation summary metrics are internally consistent and matched
def test_36_evaluation_summary_metrics_consistency():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    with open(summary_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    # Generalization analysis present
    assert "generalization_analysis" in summary
    gen = summary["generalization_analysis"]
    assert "unknown_category_rates_by_season" in gen
    assert "2024" in gen["unknown_category_rates_by_season"]
    assert "2025" in gen["unknown_category_rates_by_season"]
    assert "2026" in gen["unknown_category_rates_by_season"]

    strat = summary["strategy_backtest_alignment"]
    assert strat["exact_strategy_match_rate"] == "34.5%"
    assert strat["partial_strategy_match_rate"] == "48.3%"
    assert strat["stop_count_accuracy"] == "58.6%"
    assert strat["evaluated_races_count"] == 29
    assert strat["negative_savings_preserved"] is True
    # Simulated savings clearly labeled as simulation
    assert "simulation" in strat["counterfactual_method"].lower() or "simulated" in strat["counterfactual_method"].lower()


# Criterion 37: SC/VSC neutralization propagation across simulation and API
def test_37_sc_vsc_neutralization_propagation():
    sim = RaceSimulator()
    stints = [
        StintPlan(compound="MEDIUM", laps=20, start_lap=1, end_lap=20),
        StintPlan(compound="HARD", laps=37, start_lap=21, end_lap=57)
    ]

    # Full SC simulation
    t_full, _, meta_full = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.8,
        sc_type="FULL_SC"
    )

    # VSC simulation
    t_vsc, _, meta_vsc = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.8,
        sc_type="VSC"
    )

    assert meta_full["sc_type"] == "FULL_SC"
    assert meta_vsc["sc_type"] == "VSC"
    assert meta_full["pit_loss_sc_s"] == pytest.approx(14.5, abs=0.5)
    assert meta_vsc["pit_loss_vsc_s"] == pytest.approx(17.5, abs=0.5)
    assert (meta_full["pit_loss_green_s"] - meta_full["pit_loss_sc_s"]) == pytest.approx(10.3, abs=0.5)
    assert (meta_vsc["pit_loss_green_s"] - meta_vsc["pit_loss_vsc_s"]) == pytest.approx(7.3, abs=0.5)
    # Expected discount under Full SC is greater than VSC
    assert meta_full["expected_sc_discount_s"] > meta_vsc["expected_sc_discount_s"]
    # Total race time reflects greater pit-loss savings under Full SC
    assert t_full < t_vsc

    # Optimizer propagation
    opts_full = sim.optimize_strategies(
        circuit_id="bahrain",
        total_laps=57,
        driver="VER",
        sc_probability=0.8,
        sc_type="FULL_SC"
    )
    opts_vsc = sim.optimize_strategies(
        circuit_id="bahrain",
        total_laps=57,
        driver="VER",
        sc_probability=0.8,
        sc_type="VSC"
    )
    assert opts_full[0]["sc_type"] == "FULL_SC"
    assert opts_vsc[0]["sc_type"] == "VSC"


# Criterion 38: Zero SC probability yields zero expected SC discount
def test_38_zero_sc_probability_zero_discount():
    sim = RaceSimulator()
    stints = [
        StintPlan(compound="MEDIUM", laps=20, start_lap=1, end_lap=20),
        StintPlan(compound="HARD", laps=37, start_lap=21, end_lap=57)
    ]
    _, _, meta_zero = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_probability=0.0
    )
    assert meta_zero["expected_sc_discount_s"] == 0.0
    assert meta_zero["sc_probability"] == 0.0


# Criterion 39: Explicit SC window applies pit-loss condition strictly to overlapping stops
def test_39_explicit_sc_window_pit_condition():
    sim = RaceSimulator()
    stints = [
        StintPlan(compound="MEDIUM", laps=15, start_lap=1, end_lap=15),
        StintPlan(compound="HARD", laps=20, start_lap=16, end_lap=35),
        StintPlan(compound="HARD", laps=22, start_lap=36, end_lap=57)
    ]

    # Explicit VSC between lap 14 and 17 (Stop 1 is lap 15 -> inside; Stop 2 is lap 35 -> outside)
    _, records, meta = sim.simulate_lap_by_lap(
        circuit_id="bahrain",
        stints=stints,
        total_laps=57,
        driver="VER",
        sc_type="VSC",
        sc_start_lap=14,
        sc_end_lap=17
    )
    pit_stops = [r for r in records if r["is_pit_stop"]]
    assert len(pit_stops) == 2
    assert pit_stops[0]["pit_condition"] == "VSC"
    assert pit_stops[0]["pit_time_s"] == meta["pit_loss_vsc_s"]
    assert pit_stops[1]["pit_condition"] == "GREEN"
    assert pit_stops[1]["pit_time_s"] == meta["pit_loss_green_s"]


# Criterion 40: Season-aware constructor mapping and feature encoding
def test_40_season_aware_constructor_mappings_all():
    from ml.src.f1_strategy.features.builder import FeatureBuilder, resolve_driver_team, normalize_team_name

    # HAM: 2024=Mercedes, 2025=Ferrari, 2026=Ferrari
    assert resolve_driver_team("HAM", 2024) == "Mercedes"
    assert resolve_driver_team("HAM", 2025) == "Ferrari"
    assert resolve_driver_team("HAM", 2026) == "Ferrari"

    # SAI: 2024=Ferrari, 2025=Williams, 2026=Williams
    assert resolve_driver_team("SAI", 2024) == "Ferrari"
    assert resolve_driver_team("SAI", 2025) == "Williams"
    assert resolve_driver_team("SAI", 2026) == "Williams"

    # RUS: 2021=Williams, 2022=Mercedes, 2025=Mercedes
    assert resolve_driver_team("RUS", 2021) == "Williams"
    assert resolve_driver_team("RUS", 2022) == "Mercedes"

    # Explicit user team override must not be wiped out
    assert normalize_team_name("McLaren", "HAM", 2025) == "McLaren"
    # Unspecified or empty team resolves to season-aware team
    assert normalize_team_name(None, "HAM", 2025) == "Ferrari"
    assert normalize_team_name("", "SAI", 2025) == "Williams"

    # Encoded category mapping check
    fb = FeatureBuilder()
    row_ham_2025 = {"driver": "HAM", "team": None, "season": 2025, "circuit": "bahrain", "compound": "MEDIUM", "tyre_life": 10, "lap_number": 15, "stint": 1, "track_status": "1", "clean_pace_rolling": 93.0, "reg_era": "ground_effect_18in"}
    encoded = fb.transform(pd.DataFrame([row_ham_2025]))
    # Team encoded index should match Ferrari's index
    ferrari_idx = fb.mappings["team"]["Ferrari"]
    assert encoded["team_encoded"].iloc[0] == ferrari_idx


# Criterion 41: Optimizer benchmark methodology fairness (cold vs warm, alternating, no bias)
def test_41_optimizer_benchmark_cache_fairness():
    bench_file = MODELS_DIR / "optimizer_optimality_benchmark.json"
    assert bench_file.exists(), "Benchmark artifact missing."
    with open(bench_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert "mean_optimality_gap_s" in data
    assert data["mean_optimality_gap_s"] == 0.0
    assert data["test_cases_count"] >= 9

    # Check 1-stop, 2-stop, and 3-stop present
    search_types = " ".join([c["search_type"] for c in data["results"]])
    assert "1-Stop" in search_types and "2-Stop" in search_types and "3-Stop" in search_types

    for case in data["results"]:
        assert "exhaustive" in case
        assert "coarse_to_fine" in case
        assert case["exhaustive"]["cold_runtime_ms"] > 0
        assert case["coarse_to_fine"]["warm_runtime_median_ms"] > 0
        assert case["optimality_gap_s"] == pytest.approx(0.0, abs=0.01)

    assert "methodology" in data
    cache_mitigation = data["methodology"].get("cache_fairness_controls", "")
    assert "alternate" in cache_mitigation.lower() or "clear" in cache_mitigation.lower()


# Criterion 42: Generalization analysis with aligned sample counts and known vs unseen error
def test_42_generalization_analysis_aligned_samples():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    assert summary_path.exists()
    with open(summary_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    gen = data.get("generalization_analysis", {})
    assert "performance_by_known_vs_unseen_categories" in gen
    known_unseen = gen["performance_by_known_vs_unseen_categories"]

    for season in ["2024", "2025", "2026"]:
        assert season in known_unseen
        s_data = known_unseen[season]
        s_rates = gen["unknown_category_rates_by_season"][season]
        total_eval = s_rates["total_laps"]

        # Known vs unseen teams
        kt = s_data["known_teams"]["samples"]
        ut = s_data["unseen_teams"]["samples"]
        assert kt + ut == total_eval, f"Season {season}: {kt} + {ut} != {total_eval}"

        # Known vs unseen drivers
        kd = s_data["known_drivers"]["samples"]
        ud = s_data["unseen_drivers"]["samples"]
        assert kd + ud == total_eval, f"Season {season}: {kd} + {ud} != {total_eval}"


# Criterion 43: Undercut analysis terminology and UNAVAILABLE success rates
def test_43_undercut_analysis_terminology():
    summary_path = MODELS_DIR / "evaluation_summary.json"
    with open(summary_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    undercut = data.get("strategy_backtest_alignment", {}).get("undercut_analysis", {})
    assert undercut.get("metric_name") == "cross_stint_fresh_tyre_pace_delta"
    assert "cross_stint_fresh_tyre_pace_delta_mean_s" in undercut
    assert "cross_stint_fresh_tyre_pace_delta_median_s" in undercut
    assert undercut.get("undercut_success_rate_pct") is None
    assert undercut.get("overcut_success_rate_pct") is None
    assert "METHODOLOGICAL LIMITATION" in undercut.get("notes", "")


# Criterion 44: Secret scanner with Git history audit and HEAD purity
def test_44_secret_scanner_git_history_audit():
    import subprocess
    res = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "scan_secrets.py")], capture_output=True, text=True)
    assert res.returncode == 0
    assert "Zero secrets or credentials detected across all tracked files" in res.stdout
    assert "Auditing Git history for historical credential occurrences" in res.stdout


# Criterion 45: QuickML provenance consistency between cloud and local fallback
def test_45_quickml_provenance_consistency():
    import os
    client = TestClient(fastapi_app)
    orig = os.environ.pop("QUICKML_ENDPOINT_KEY", None)
    try:
        res = client.post("/api/predict/quickml", json={
            "driver": "VER",
            "team": "Red Bull",
            "compound": "MEDIUM",
            "tyre_life": 12,
            "lap_number": 20
        })
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "fallback_active"
        assert data["source"] == "local_champion_model_fallback"
        assert data["source"] != "zoho_catalyst_quickml"
    finally:
        if orig:
            os.environ["QUICKML_ENDPOINT_KEY"] = orig


# Criterion 46: /api/debug/post endpoint is strictly unavailable and never leaks headers or body
def test_46_debug_post_endpoint_strictly_unavailable():
    client = TestClient(fastapi_app)
    res = client.post("/api/debug/post", json={"test_payload": "secret_value"})
    assert res.status_code == 404, f"Expected 404 for /api/debug/post, got {res.status_code}"

    # Also test against native AppSail handler directly
    from io import BytesIO
    from unittest.mock import MagicMock
    from main import F1AppSailHandler

    handler = F1AppSailHandler.__new__(F1AppSailHandler)
    handler.headers = {"Authorization": "Bearer test-secret-token", "Content-Length": "31"}
    handler.rfile = BytesIO(b'{"test_payload": "secret_value"}')
    handler.wfile = BytesIO()
    handler.path = "/api/debug/post"
    handler.send_response = MagicMock()
    handler.send_header = MagicMock()
    handler.end_headers = MagicMock()

    handler.do_POST()
    sent_output = handler.wfile.getvalue().decode("utf-8")
    assert "Authorization" not in sent_output
    assert "Bearer test-secret-token" not in sent_output
    assert "POST endpoint not found" in sent_output or "Endpoint not found" in sent_output


# Criterion 47: VSC neutralization reaches optimizer and changes pit loss & discount at API level
def test_47_vsc_neutralization_api_level_optimizer_pit_loss():
    from app.schemas.strategy import SimulateResponse

    # Verify duplicate sc_type field removed from schema
    assert "sc_type" in SimulateResponse.model_fields
    # Field count / schema definition integrity
    field_names = list(SimulateResponse.model_fields.keys())
    assert field_names.count("sc_type") == 1

    client = TestClient(fastapi_app)

    # 1. Request with FULL_SC
    res_full = client.post("/api/strategy/simulate", json={
        "circuit_id": "bahrain",
        "driver": "VER",
        "total_laps": 57,
        "sc_probability": 0.50,
        "sc_type": "FULL_SC"
    })
    assert res_full.status_code == 200
    data_full = res_full.json()
    assert data_full["sc_type"] == "FULL_SC"
    top_full = data_full["strategies"][0]
    assert top_full["sc_type"] == "FULL_SC"
    discount_full = top_full.get("expected_sc_discount_s", 0.0)

    # 2. Request with VSC
    res_vsc = client.post("/api/strategy/simulate", json={
        "circuit_id": "bahrain",
        "driver": "VER",
        "total_laps": 57,
        "sc_probability": 0.50,
        "sc_type": "VSC"
    })
    assert res_vsc.status_code == 200
    data_vsc = res_vsc.json()
    assert data_vsc["sc_type"] == "VSC"
    top_vsc = data_vsc["strategies"][0]
    assert top_vsc["sc_type"] == "VSC"
    discount_vsc = top_vsc.get("expected_sc_discount_s", 0.0)

    # VSC savings (+7.3s) is lower than FULL_SC savings (+10.3s)
    # Therefore, expected SC discount under VSC must be strictly less than FULL_SC
    assert discount_full > 0.0
    assert discount_vsc > 0.0
    assert discount_vsc < discount_full
    assert top_vsc["total_time_s"] != top_full["total_time_s"]


