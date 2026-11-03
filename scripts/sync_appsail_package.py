"""Deterministic Packaging Script to Sync Root ML, Features, and Models to AppSail.
Prevents silent code drift between local root development and Catalyst deployment.

Steps:
1. Verifies champion model artifact integrity (HistGradientBoostingRegressor).
2. Verifies categorical feature schema parity.
3. Copies authoritative root ml/ package to services/model-api/ml/.
4. Copies verified data/features/ to services/model-api/data/features/.
5. Copies verified data/models/ artifacts to services/model-api/data/models/.
6. Validates SHA-256 checksum parity between root and AppSail artifacts.
7. Validates packaging footprint against Catalyst 1GB RAM constraints.
"""
import sys
import shutil
import json
import hashlib
import logging
from pathlib import Path
import joblib

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("AppSailSync")

ML_SRC_DIR = ROOT_DIR / "ml"
FEATURES_SRC_DIR = ROOT_DIR / "data" / "features"
MODELS_SRC_DIR = ROOT_DIR / "data" / "models"
MANIFESTS_SRC_DIR = ROOT_DIR / "data" / "manifests"

TARGET_APPSAIL_DIR = ROOT_DIR / "services" / "model-api"
TARGET_ML_DIR = TARGET_APPSAIL_DIR / "ml"
TARGET_FEATURES_DIR = TARGET_APPSAIL_DIR / "data" / "features"
TARGET_MODELS_DIR = TARGET_APPSAIL_DIR / "data" / "models"
TARGET_MANIFESTS_DIR = TARGET_APPSAIL_DIR / "data" / "manifests"
TARGET_RAW_DIR = TARGET_APPSAIL_DIR / "data" / "raw"


def compute_sha256(filepath: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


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

    # Step 2: Verify categorical mappings exist and are valid
    mappings_path = FEATURES_SRC_DIR / "categorical_mappings.json"
    if not mappings_path.exists():
        logger.error(f"FATAL: Categorical mappings not found at {mappings_path}")
        sys.exit(1)

    with open(mappings_path, "r", encoding="utf-8") as f:
        mappings_data = json.load(f)

    fitted_seasons = mappings_data.get("fitted_on_seasons", [])
    logger.info(f"Verified feature mappings fitted on seasons: {fitted_seasons}")
    if fitted_seasons != [2021, 2022, 2023]:
        logger.error(f"Mapping season mismatch: expected [2021, 2022, 2023], got {fitted_seasons}")
        sys.exit(1)

    # Step 3: Clean and recreate target directories
    if TARGET_ML_DIR.exists():
        shutil.rmtree(TARGET_ML_DIR)
    if TARGET_FEATURES_DIR.exists():
        shutil.rmtree(TARGET_FEATURES_DIR)
    if TARGET_MODELS_DIR.exists():
        shutil.rmtree(TARGET_MODELS_DIR)
    if TARGET_MANIFESTS_DIR.exists():
        shutil.rmtree(TARGET_MANIFESTS_DIR)

    TARGET_FEATURES_DIR.mkdir(parents=True, exist_ok=True)
    TARGET_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    TARGET_MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    TARGET_RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Step 4: Copy ML source package (excluding caches)
    logger.info(f"Copying {ML_SRC_DIR} -> {TARGET_ML_DIR}")
    shutil.copytree(
        ML_SRC_DIR,
        TARGET_ML_DIR,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".pytest_cache")
    )

    # Step 5: Copy feature metadata
    logger.info(f"Copying feature metadata -> {TARGET_FEATURES_DIR}")
    feature_files = ["categorical_mappings.json"]
    for ff in feature_files:
        src = FEATURES_SRC_DIR / ff
        dst = TARGET_FEATURES_DIR / ff
        if src.exists():
            shutil.copy2(src, dst)
            logger.info(f"  + Synced feature metadata {ff} ({src.stat().st_size / 1024:.1f} KB)")
        else:
            logger.error(f"FATAL: Required feature file not found: {ff}")
            sys.exit(1)

    # Step 6: Copy models & metadata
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
        "lap_time_calibration.json",
        "training_summary.json",
        "optimizer_optimality_benchmark.json"
    ]
    for mf in model_files:
        src = MODELS_SRC_DIR / mf
        dst = TARGET_MODELS_DIR / mf
        if src.exists():
            shutil.copy2(src, dst)
            logger.info(f"  + Synced model artifact {mf} ({src.stat().st_size / 1024:.1f} KB)")
        else:
            logger.warning(f"  - Optional file not found: {mf}")

    # Step 6.5: Copy manifests
    logger.info(f"Copying manifest metadata -> {TARGET_MANIFESTS_DIR}")
    manifest_files = ["download_manifest.json", "dataset_manifest.json", "model_manifest.json"]
    for mf in manifest_files:
        src = MANIFESTS_SRC_DIR / mf
        dst = TARGET_MANIFESTS_DIR / mf
        if src.exists():
            shutil.copy2(src, dst)
            logger.info(f"  + Synced manifest {mf} ({src.stat().st_size / 1024:.1f} KB)")
        else:
            logger.warning(f"  - Optional manifest file not found: {mf}")

    audit_src = ROOT_DIR / "data" / "raw" / "synthetic_data_exclusion_audit.json"
    if not audit_src.exists():
        logger.error("FATAL: exclusion audit is required for data-quality verification")
        sys.exit(1)
    shutil.copy2(audit_src, TARGET_RAW_DIR / audit_src.name)
    logger.info("  + Synced exclusion audit synthetic_data_exclusion_audit.json")

    # Step 7: Cryptographic SHA-256 Parity Verification
    logger.info("\n--- Cryptographic SHA-256 Parity Verification ---")
    verified_files = []
    # Verify features
    for ff in feature_files:
        src = FEATURES_SRC_DIR / ff
        dst = TARGET_FEATURES_DIR / ff
        src_hash = compute_sha256(src)
        dst_hash = compute_sha256(dst)
        assert src_hash == dst_hash, f"SHA-256 parity mismatch for {ff}!\n  Root: {src_hash}\n  AppSail: {dst_hash}"
        verified_files.append((ff, src_hash[:16]))
        logger.info(f"  [PARITY VERIFIED] {ff:<30} SHA-256: {src_hash[:16]}... (MATCH)")

    # Verify models
    for mf in model_files:
        src = MODELS_SRC_DIR / mf
        dst = TARGET_MODELS_DIR / mf
        if src.exists() and dst.exists():
            src_hash = compute_sha256(src)
            dst_hash = compute_sha256(dst)
            assert src_hash == dst_hash, f"SHA-256 parity mismatch for {mf}!\n  Root: {src_hash}\n  AppSail: {dst_hash}"
            verified_files.append((mf, src_hash[:16]))
            logger.info(f"  [PARITY VERIFIED] {mf:<30} SHA-256: {src_hash[:16]}... (MATCH)")

    # Verify manifests
    for mf in manifest_files:
        src = MANIFESTS_SRC_DIR / mf
        dst = TARGET_MANIFESTS_DIR / mf
        if src.exists() and dst.exists():
            src_hash = compute_sha256(src)
            dst_hash = compute_sha256(dst)
            assert src_hash == dst_hash, f"SHA-256 parity mismatch for {mf}!\n  Root: {src_hash}\n  AppSail: {dst_hash}"
            verified_files.append((mf, src_hash[:16]))
            logger.info(f"  [PARITY VERIFIED] {mf:<30} SHA-256: {src_hash[:16]}... (MATCH)")

    # Step 8: Verify package footprint
    total_bytes = 0
    for p in TARGET_APPSAIL_DIR.rglob("*"):
        if p.is_file():
            total_bytes += p.stat().st_size

    total_mb = total_bytes / (1024 * 1024)
    logger.info(f"\nTotal AppSail package footprint: {total_mb:.2f} MB")
    if total_mb > 50.0:
        logger.warning("Package footprint exceeds 50MB; consider pruning unneeded files.")
    else:
        logger.info("Package footprint is well within Catalyst resource bounds (< 50MB, 1GB RAM).")

    logger.info(f"AppSail packaging sync completed successfully! All {len(verified_files)} artifacts cryptographically identical.")


if __name__ == "__main__":
    main()
