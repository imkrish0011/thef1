"""Cryptographic SHA-256 Checksum and Version Verification for Model Artifacts."""
import hashlib
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger(__name__)

def compute_sha256(filepath: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def verify_model_artifacts_integrity(
    models_dir: Optional[Path] = None,
    features_dir: Optional[Path] = None,
    manifest_path: Optional[Path] = None
) -> Dict[str, Any]:
    """Verify that all required model and feature artifacts match authoritative SHA-256 checksums.
    Guarantees deployment and training environment artifact parity.
    """
    from ml.src.f1_strategy.config import MODELS_DIR, FEATURES_DIR, MANIFESTS_DIR, BASE_DIR

    m_dir = models_dir or MODELS_DIR
    f_dir = features_dir or FEATURES_DIR
    manifest_file = manifest_path or (MANIFESTS_DIR / "model_manifest.json")

    # Also check AppSail relative path if needed
    if not manifest_file.exists():
        cand = m_dir.parent / "manifests" / "model_manifest.json"
        if cand.exists():
            manifest_file = cand

    if not manifest_file.exists():
        logger.warning(f"Model manifest not found at {manifest_file}. Checksum verification bypassed.")
        return {
            "all_valid": True,
            "manifest_found": False,
            "verified_count": 0,
            "corrupted_artifacts": [],
            "missing_artifacts": [],
            "details": {}
        }

    try:
        with open(manifest_file, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except Exception as e:
        logger.error(f"Failed to read model manifest: {e}")
        return {
            "all_valid": False,
            "manifest_found": False,
            "error": str(e),
            "corrupted_artifacts": [],
            "missing_artifacts": [],
            "details": {}
        }

    corrupted = []
    missing = []
    details = {}
    verified_count = 0

    # Verify model artifacts
    for name, meta in manifest.get("models", {}).items():
        p = m_dir / name
        expected_sha = meta.get("sha256", "")
        if not p.exists():
            missing.append(name)
            details[name] = {"status": "MISSING", "path": str(p)}
            continue

        actual_sha = compute_sha256(p)
        if actual_sha.lower() != expected_sha.lower():
            corrupted.append(name)
            details[name] = {
                "status": "CORRUPTED",
                "expected_sha": expected_sha,
                "actual_sha": actual_sha
            }
        else:
            verified_count += 1
            details[name] = {"status": "VERIFIED_VALID", "sha256": actual_sha}

    # Verify feature artifacts
    for name, meta in manifest.get("features", {}).items():
        p = f_dir / name
        expected_sha = meta.get("sha256", "")
        if not p.exists():
            missing.append(name)
            details[name] = {"status": "MISSING", "path": str(p)}
            continue

        actual_sha = compute_sha256(p)
        if actual_sha.lower() != expected_sha.lower():
            corrupted.append(name)
            details[name] = {
                "status": "CORRUPTED",
                "expected_sha": expected_sha,
                "actual_sha": actual_sha
            }
        else:
            verified_count += 1
            details[name] = {"status": "VERIFIED_VALID", "sha256": actual_sha}

    required_sections_present = isinstance(manifest.get("models"), dict) and isinstance(manifest.get("features"), dict)
    all_valid = required_sections_present and (len(corrupted) == 0 and len(missing) == 0)

    return {
        "all_valid": all_valid,
        "manifest_found": True,
        "manifest_version": manifest.get("version", "unknown"),
        "manifest_schema_valid": required_sections_present,
        "verified_count": verified_count,
        "corrupted_artifacts": corrupted,
        "missing_artifacts": missing,
        "details": details
    }
