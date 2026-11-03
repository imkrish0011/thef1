"""Install Linux/Python 3.11 wheels into the AppSail build directory."""
from pathlib import Path
import shutil
import subprocess
import sys

target = Path(__file__).resolve().parent / ".catalyst_deps"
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
