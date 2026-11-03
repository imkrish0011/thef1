"""Install Linux/Python 3.11 wheels into the AppSail build directory."""
from pathlib import Path
import shutil
import subprocess
import sys
import hashlib


def requirements_fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

target = Path(__file__).resolve().parent / ".catalyst_deps"
requirements = Path(__file__).resolve().parent / "requirements.txt"
marker = target / ".requirements.sha256"
fingerprint = requirements_fingerprint(requirements)
if marker.exists() and marker.read_text(encoding="utf-8").strip() == fingerprint:
    print("AppSail dependency directory is already prepared; skipping reinstall.")
    raise SystemExit(0)

shutil.rmtree(target, ignore_errors=True)
target.mkdir(parents=True, exist_ok=True)

command = [
    sys.executable, "-m", "pip", "install",
    "--disable-pip-version-check", "--no-cache-dir", "--upgrade",
    "--platform", "manylinux2014_x86_64",
    "--implementation", "cp", "--python-version", "3.11", "--abi", "cp311",
    "--only-binary=:all:", "-r", "requirements.txt", "-t", str(target),
]
subprocess.run(command, cwd=target.parent, check=True)
marker.write_text(fingerprint, encoding="utf-8")
