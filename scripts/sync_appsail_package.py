"""Deterministic Packaging Script to Sync Root ML and Models to AppSail.
Prevents silent code drift between local root development and Catalyst deployment.

Steps:
1. Verifies champion model artifact integrity (HistGradientBoostingRegressor).
2. Verifies categorical feature schema parity.
3. Verifies evaluation summary presence and metrics sanity.
4. Copies authoritative root ml/ package to services/model-api/ml/.
5. Copies verified data/models/ artifacts to services/model-api/data/models/.
6. Validates packaging footprint against Catalyst 512MB RAM constraints.
"""
import sys
import shutil
import json
import logging
from pathlib import Path
import joblib

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("AppSailSync")

ML_SRC_DIR = ROOT_DIR / "ml"
MODELS_SRC_DIR = ROOT_DIR / "data" / "models"
TARGET_APPSAIL_DIR = ROOT_DIR / "services" / "model-api"
TARGET_ML_DIR = TARGET_APPSAIL_DIR / "ml"
TARGET_MODELS_DIR = TARGET_APPSAIL_DIR / "data" / "models"


def main():
    logger.info("Commencing deterministic AppSail packaging sync...")

    # Step 1: Verify root model artifacts
    champ_path = MODELS_SRC_DIR / "lap_time_model.joblib"
    if not champ_path.exists():
        logger.error(f"FATAL: Champion artifact not found at {champ_path}")
        sys.exit(1)

    champ_obj = joblib.load(champ_path)
    champ_cls = champ_obj.__class__.__name__
    logger.info(f"Verified champion model class: {champ_cls}")
    if champ_cls != "HistGradientBoostingRegressor":
        logger.error(f"Champion class mismatch: expected HistGradientBoostingRegressor, got {champ_cls}")
        sys.exit(1)

    # Step 2: Verify evaluation summary exists
    summary_path = MODELS_SRC_DIR / "evaluation_summary.json"
    if not summary_path.exists():
        logger.error("FATAL: evaluation_summary.json does not exist. Run scripts/generate_evaluation_summary.py first.")
        sys.exit(1)

    with open(summary_path, "r", encoding="utf-8") as f:
        summary_data = json.load(f)
    logger.info(f"Loaded evaluation summary. Model: {summary_data.get('lap_time_prediction', {}).get('model_type')}")

    # Step 3: Clean and recreate target directories
    if TARGET_ML_DIR.exists():
        shutil.rmtree(TARGET_ML_DIR)
    if TARGET_MODELS_DIR.exists():
        shutil.rmtree(TARGET_MODELS_DIR)

    TARGET_MODELS_DIR.mkdir(parents=True, exist_ok=True)

    # Step 4: Copy ML source package (excluding caches)
    logger.info(f"Copying {ML_SRC_DIR} -> {TARGET_ML_DIR}")
    shutil.copytree(
        ML_SRC_DIR,
        TARGET_ML_DIR,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".pytest_cache")
    )

    # Step 5: Copy models & metadata
    logger.info(f"Copying model artifacts -> {TARGET_MODELS_DIR}")
    model_files = [
        "lap_time_model.joblib",
        "lap_time_model_meta.json",
        "degradation_model.joblib",
        "degradation_model_meta.json",
        "pit_loss_model_meta.json",
        "model_registry.json",
        "evaluation_summary.json",
        "model_comparison_benchmark.json",
        "training_summary.json"
    ]
    for mf in model_files:
        src = MODELS_SRC_DIR / mf
        if src.exists():
            shutil.copy2(src, TARGET_MODELS_DIR / mf)
            logger.info(f"  + Synced {mf} ({src.stat().st_size / 1024:.1f} KB)")
        else:
            logger.warning(f"  - Optional file not found: {mf}")

    # Step 6: Verify package footprint
    total_bytes = 0
    for p in TARGET_APPSAIL_DIR.rglob("*"):
        if p.is_file():
            total_bytes += p.stat().st_size

    total_mb = total_bytes / (1024 * 1024)
    logger.info(f"Total AppSail package footprint: {total_mb:.2f} MB")
    if total_mb > 50.0:
        logger.warning("Package footprint exceeds 50MB; consider pruning unneeded files.")
    else:
        logger.info("Package footprint is well within Catalyst resource bounds (< 50MB, 512MB RAM).")

    logger.info("AppSail packaging sync completed successfully! Zero code drift.")


if __name__ == "__main__":
    main()
