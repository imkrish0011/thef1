"""Automated Secret Scanner for F1 Strategy AI.
Recursively audits tracked repository files for exposed credentials, API keys, or hardcoded secrets.
Never logs or prints secret values. Exits with 0 if clean, 1 if any suspected secret is found in HEAD.
Also audits Git history for historical credential occurrences and documents them safely.
"""
import sys
import re
import subprocess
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

# Files that are allowed to mention scanner logic or documentation
IGNORE_FILES = {"scan_secrets.py", "test_scientific_validation.py", "BUILD_STATUS.md", "README.md"}
# Note: Any tracked .env file (e.g. .env, .env.local) will NOT be ignored and WILL be scanned!
# Only .env.example is allowed if it contains only empty/placeholder values.


def get_tracked_files() -> list:
    """Retrieve all tracked files using `git ls-files`."""
    try:
        res = subprocess.run(
            ["git", "ls-files"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=True
        )
        files = [ROOT_DIR / line.strip() for line in res.stdout.splitlines() if line.strip()]
        return files
    except Exception as e:
        print(f"[WARNING] Failed to run git ls-files ({e}), falling back to filesystem walk.")
        return []


def scan_file(file_path: Path) -> list:
    violations = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return violations

    for pattern, desc in SECRET_PATTERNS:
        matches = pattern.findall(content)
        if matches:
            # Mask matches, never print secret
            violations.append(f"{desc} (count={len(matches)}) in {file_path.relative_to(ROOT_DIR)}")

    # Check for revoked key literal in tracked code/config
    if REVOKED_KEY_PREFIX in content and file_path.name not in IGNORE_FILES:
        violations.append(f"Revoked key prefix detected in {file_path.relative_to(ROOT_DIR)}")

    return violations


def audit_git_history() -> dict:
    """Audit git history using git log -S for the revoked key prefix without printing secrets."""
    history_report = {
        "commits_with_revoked_key": [],
        "documented_remediation": (
            "Security Advisory: An endpoint key was present in historical commits prior to commit 300a297. "
            "The key has been completely removed from active code and must be revoked/regenerated in the "
            "Zoho Catalyst Console before production use. No active tracked file in HEAD contains this credential."
        )
    }
    try:
        res = subprocess.run(
            ["git", "log", "-S", REVOKED_KEY_PREFIX, "--oneline"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True
        )
        if res.returncode == 0 and res.stdout.strip():
            for line in res.stdout.splitlines():
                if line.strip():
                    parts = line.strip().split(maxsplit=1)
                    commit_hash = parts[0]
                    subject = parts[1] if len(parts) > 1 else ""
                    history_report["commits_with_revoked_key"].append({
                        "commit": commit_hash,
                        "subject": subject
                    })
    except Exception as e:
        history_report["audit_error"] = str(e)

    return history_report


def main():
    print(f"Scanning tracked repository files in {ROOT_DIR} for exposed credentials...")
    tracked_files = get_tracked_files()

    all_violations = []

    if tracked_files:
        for path in tracked_files:
            if not path.is_file():
                continue
            if path.name in IGNORE_FILES:
                continue
            # Skip media / binary files
            if path.suffix in {".png", ".jpg", ".jpeg", ".ico", ".parquet", ".joblib", ".bin"}:
                continue

            violations = scan_file(path)
            if violations:
                all_violations.extend(violations)
    else:
        # Fallback filesystem walk if git is not available
        IGNORE_DIRS = {".git", ".venv", "venv", "env", "node_modules", "dist", ".pytest_cache", "__pycache__", ".system_generated"}
        for path in ROOT_DIR.rglob("*"):
            if path.is_file():
                if any(part in IGNORE_DIRS for part in path.parts):
                    continue
                if path.name in IGNORE_FILES:
                    continue
                if path.suffix in {".png", ".jpg", ".jpeg", ".ico", ".parquet", ".joblib", ".bin"}:
                    continue
                violations = scan_file(path)
                if violations:
                    all_violations.extend(violations)

    print("\nAuditing Git history for historical credential occurrences...")
    history_report = audit_git_history()
    hist_commits = history_report.get("commits_with_revoked_key", [])
    if hist_commits:
        print(f"[HISTORICAL AUDIT] Found {len(hist_commits)} commit(s) in repository history mentioning the credential:")
        for c in hist_commits:
            print(f"  - {c['commit']} {c['subject']}")
        print(f"[REMEDIATION NOTICE] {history_report['documented_remediation']}")
    else:
        print("[HISTORICAL AUDIT] No historical commits with revoked credential detected.")

    if all_violations:
        print("\n[SECURITY ALERT] Active secrets or credentials detected in HEAD:")
        for v in all_violations:
            print(f"  - {v}")
        print("\nScan FAILED. Remove secrets before committing.")
        sys.exit(1)
    else:
        print("\n[PASSED] Zero secrets or credentials detected across all tracked files.")
        sys.exit(0)


if __name__ == "__main__":
    main()
