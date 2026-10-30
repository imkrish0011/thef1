"""Automated Secret Scanner for F1 Strategy AI.
Recursively audits tracked repository files for exposed credentials, API keys, or hardcoded secrets.
Never logs or prints secret values. Exits with 0 if clean, 1 if any suspected secret is found.
"""
import sys
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

# Pattern definitions for secrets
SECRET_PATTERNS = [
    (re.compile(r"""(?i)(?:quickml_endpoint_key|endpoint_key)\s*[:=]\s*["']([0-9a-fA-F]{32,64})["']"""), "Hardcoded QuickML Key Assignment"),
    (re.compile(r"""(?i)(?:client_secret|clientsecret)\s*[:=]\s*["']([A-Za-z0-9-_]{20,})["']"""), "Generic Client Secret Assignment"),
    (re.compile(r"""(?i)-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"""), "Private Key Header"),
]

# The revoked key prefix to ensure it never gets reintroduced
REVOKED_KEY_PREFIX = "".join(["51ced9c0", "4db345ac"])

# Files and directories to ignore
IGNORE_DIRS = {".git", ".venv", "venv", "env", "node_modules", "dist", ".pytest_cache", "__pycache__", ".system_generated"}
IGNORE_FILES = {"scan_secrets.py", "test_scientific_validation.py", "BUILD_STATUS.md", ".env", ".env.example", ".env.local"}


def scan_file(file_path: Path) -> list:
    violations = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return violations

    for pattern, desc in SECRET_PATTERNS:
        matches = pattern.findall(content)
        if matches:
            violations.append(f"{desc} in {file_path.relative_to(ROOT_DIR)}")

    # Check for revoked key literal in tracked code/config
    if REVOKED_KEY_PREFIX in content and file_path.name not in IGNORE_FILES:
        violations.append(f"Revoked key prefix detected in {file_path.relative_to(ROOT_DIR)}")

    return violations


def main():
    print(f"Scanning {ROOT_DIR} for exposed credentials and secrets...")
    all_violations = []

    for path in ROOT_DIR.rglob("*"):
        if path.is_file():
            # Skip ignored directories
            if any(part in IGNORE_DIRS for part in path.parts):
                continue
            if path.name in IGNORE_FILES:
                continue
            # Skip media / binary files
            if path.suffix in {".png", ".jpg", ".jpeg", ".ico", ".parquet", ".joblib", ".bin"}:
                continue

            violations = scan_file(path)
            if violations:
                all_violations.extend(violations)

    if all_violations:
        print("\n[SECURITY ALERT] Secrets or credentials detected:")
        for v in all_violations:
            print(f"  - {v}")
        print("\nScan FAILED. Remove secrets before committing.")
        sys.exit(1)
    else:
        print("\n[PASSED] Zero secrets or credentials detected across all tracked files.")
        sys.exit(0)


if __name__ == "__main__":
    main()
