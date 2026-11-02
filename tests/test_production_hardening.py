"""Test Suite for Production Hardening, Checksums, Containerization, and Scientific Integrity.
Covers:
1. Cryptographic SHA-256 checksum verification.
2. Singleton dependency container initialization and object reuse.
3. Full 10-stage operational readiness check.
4. Complete provenance tracking across prediction and strategy simulation.
5. Fallback behavior when model loading fails.
6. Non-linear degradation, quadratic cliff dynamics, and confidence intervals.
7. Separation of pit transit loss from stationary service time.
8. Two-compound mandatory FIA dry rule validation.
9. Strategy candidate lattice search and optimality explanations.
10. AppSail packaging parity.
"""
import pytest
import os
import sys
import hashlib
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import MODELS_DIR, FEATURES_DIR, MANIFESTS_DIR
from ml.src.f1_strategy.models.checksums import verify_model_artifacts_integrity, compute_sha256
from ml.src.f1_strategy.container import ModelContainer
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel
from ml.src.f1_strategy.simulation.engine import RaceSimulator, StintPlan


def test_checksum_verification_valid():
    """Verify that all model artifacts match their cryptographic SHA-256 hashes."""
    res = verify_model_artifacts_integrity()
    assert res["all_valid"] is True
    assert len(res["details"]) >= 8
    for artifact, details in res["details"].items():
        assert details["status"] == "VERIFIED_VALID"
        assert len(details["sha256"]) == 64


def test_singleton_dependency_container():
    """Verify ModelContainer creates instances once, reuses them, and records metrics."""
    container = ModelContainer()
    container.initialize()

    lap1, deg1, pit1 = container.get_models()
    lap2, deg2, pit2 = container.get_models()

    assert lap1 is lap2
    assert deg1 is deg2
    assert pit1 is pit2

    sim1 = container.get_simulator()
    sim2 = container.get_simulator()
    assert sim1 is sim2

    metrics = container.get_metrics()
    assert metrics["is_initialized"] is True
    assert metrics["init_time_ms"] > 0
    assert metrics["loaded_rss_mb"] > 0
    assert metrics["has_error"] is False


def test_10_stage_operational_readiness():
    """Verify that get_detailed_readiness executes all 10 stages and passes."""
    sys.path.insert(0, str(ROOT_DIR / "services" / "model-api"))
    from app.readiness import get_detailed_readiness

    readiness = get_detailed_readiness()
    assert readiness["all_ready"] is True
    assert readiness["status"] == "ready"

    stages = readiness["stages"]
    assert stages["1_server_reachable"] is True
    assert stages["2_artifacts_present"] is True
    assert stages["3_checksums_verified"] is True
    assert stages["4_artifacts_loaded"] is True
    assert stages["5_mappings_valid"] is True
    assert stages["6_lap_inference_verified"] is True
    assert stages["7_degradation_operational"] is True
    assert stages["8_pit_loss_operational"] is True
    assert stages["9_strategy_optimization_verified"] is True
    assert stages["10_provenance_consistent"] is True


def test_lap_model_inference_and_provenance():
    """Verify lap time inference returns complete provenance without fabricating ML status."""
    lap_model = LapTimeModel()
    pred = lap_model.predict_lap("bahrain", "VER", compound="MEDIUM", lap_number=10, tyre_life=5)

    assert 70.0 < pred["predicted_lap_time_s"] < 130.0
    assert pred["is_ml_prediction"] is True
    assert pred["is_offline_fallback"] is False
    assert pred["model_provenance"] == "HistGradientBoostingRegressor"
    assert pred["prediction_source"] == "LIVE_LOCAL_CHAMPION_ML"
    assert pred["fallback_reason"] is None


def test_fallback_when_model_corrupted(tmp_path):
    """Verify graceful fallback with explicit fallback_reason when model artifact is missing."""
    empty_dir = tmp_path / "empty_models"
    empty_dir.mkdir()

    fallback_model = LapTimeModel(model_dir=empty_dir)
    assert fallback_model.is_fitted is False
    assert fallback_model.load_error is not None

    pred = fallback_model.predict_lap("bahrain", "VER", compound="MEDIUM", lap_number=10, tyre_life=5)
    assert pred["is_ml_prediction"] is False
    assert pred["is_offline_fallback"] is True
    assert pred["prediction_source"] == "PHYSICS_FALLBACK"
    assert pred["fallback_reason"] is not None


def test_non_linear_degradation_and_cliff():
    """Verify degradation model enforces quadratic cliff onset and 95% uncertainty bounds."""
    deg_model = TyreDegradationModel()
    curve = deg_model.generate_compound_curve("SOFT", max_laps=35, circuit_id="bahrain", track_temp=35.0)

    assert len(curve) == 35
    for pt in curve:
        assert pt["pace_delta_lower_s"] < pt["pace_delta_s"] < pt["pace_delta_upper_s"]
        assert pt["uncertainty_sigma_s"] > 0
        assert 0.0 <= pt["grip_percentage"] <= 100.0

    # Test cliff penalty kicks in after cliff lap (lap 18 for SOFT)
    pre_cliff_lap = curve[15]
    post_cliff_lap = curve[25]
    # Pace delta growth accelerates past cliff
    rate_early = (curve[15]["pace_delta_s"] - curve[5]["pace_delta_s"]) / 10.0
    rate_late = (curve[30]["pace_delta_s"] - curve[20]["pace_delta_s"]) / 10.0
    assert rate_late > rate_early


def test_pit_loss_separation():
    """Verify pit transit delta is strictly separated from stationary service time."""
    pit_model = PitLossModel()
    res_green = pit_model.calculate_pit_loss("bahrain", track_condition="GREEN")
    res_sc = pit_model.calculate_pit_loss("bahrain", track_condition="SC")

    assert res_green["stationary_time_s"] == pit_model.benchmark_stationary
    assert res_sc["stationary_time_s"] == pit_model.benchmark_stationary
    assert res_green["transit_loss_s"] > res_sc["transit_loss_s"]
    assert res_green["total_pit_loss_s"] > res_sc["total_pit_loss_s"]
    assert res_sc["time_saved_vs_green_s"] > 0.0

    # Effective pit loss blends probabilities properly
    eff_0 = pit_model.get_effective_pit_loss("bahrain", sc_probability=0.0)
    eff_1 = pit_model.get_effective_pit_loss("bahrain", sc_probability=1.0)
    eff_half = pit_model.get_effective_pit_loss("bahrain", sc_probability=0.5)

    assert eff_0 == res_green["total_pit_loss_s"]
    assert eff_1 == res_sc["total_pit_loss_s"]
    assert eff_1 < eff_half < eff_0


def test_strategy_validation_two_compound_rule():
    """Verify FIA dry regulation requires 2 distinct slick compounds in dry races."""
    sim = RaceSimulator()
    optimizer = sim.optimizer

    # Illegal single-compound dry strategy (MEDIUM -> MEDIUM)
    stints_illegal = [
        StintPlan(compound="MEDIUM", laps=28, start_lap=1, end_lap=28),
        StintPlan(compound="MEDIUM", laps=29, start_lap=29, end_lap=57)
    ]
    valid, reason = optimizer.validate_candidate(stints_illegal, 57, weather="DRY")
    assert valid is False
    assert "FIA Dry Regulation" in reason

    # Legal two-compound dry strategy (MEDIUM -> HARD)
    stints_legal = [
        StintPlan(compound="MEDIUM", laps=25, start_lap=1, end_lap=25),
        StintPlan(compound="HARD", laps=32, start_lap=26, end_lap=57)
    ]
    valid, reason = optimizer.validate_candidate(stints_legal, 57, weather="DRY")
    assert valid is True


def test_strategy_optimizer_metadata_and_explanation():
    """Verify strategy optimization surfaces search metadata, runtime, and why the winner won."""
    sim = RaceSimulator()
    res = sim.optimize_strategies("bahrain", total_laps=57, driver="VER", weather="DRY")

    assert len(res) >= 2
    champ = res[0]
    runner_up = res[1]

    assert champ["rank"] == 1
    assert champ["is_recommended"] is True
    assert champ["candidates_evaluated"] > 0
    assert champ["search_resolution_laps"] == 1.0
    assert champ["search_runtime_ms"] > 0
    assert champ["is_exhaustive"] is (champ["search_method"] == "exhaustive_grid")
    assert "Recommended:" in champ["explanation"]
    assert champ["total_time_s"] <= runner_up["total_time_s"]


def test_appsail_package_parity():
    """Verify that root and AppSail artifacts match with 100% SHA-256 cryptographic parity."""
    root_artifacts = [
        ("data/models/lap_time_model.joblib", "services/model-api/data/models/lap_time_model.joblib"),
        ("data/models/lap_time_model_meta.json", "services/model-api/data/models/lap_time_model_meta.json"),
        ("data/models/degradation_model.joblib", "services/model-api/data/models/degradation_model.joblib"),
        ("data/models/pit_loss_model_meta.json", "services/model-api/data/models/pit_loss_model_meta.json"),
        ("data/features/categorical_mappings.json", "services/model-api/data/features/categorical_mappings.json"),
    ]

    for root_rel, appsail_rel in root_artifacts:
        p_root = ROOT_DIR / root_rel
        p_app = ROOT_DIR / appsail_rel
        assert p_root.exists(), f"Missing root artifact: {p_root}"
        assert p_app.exists(), f"Missing AppSail artifact: {p_app}"

        h_root = hashlib.sha256(p_root.read_bytes()).hexdigest()
        h_app = hashlib.sha256(p_app.read_bytes()).hexdigest()
        assert h_root == h_app, f"SHA-256 mismatch for {root_rel}: {h_root} != {h_app}"
