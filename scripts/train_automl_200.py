"""Automated 200-Iteration High-Performance F1 Lap-Time ML Training Pipeline.
Delegates to the authoritative training engine enforcing strict chronological partitions:
- Train: 2021–2023 (Feature mappings fitted strictly on training data)
- Validation: 2024
- Held-Out Test: 2025
- Forward Test: 2026
"""
import sys
import logging
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from scripts.train_models import run_training

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("TrainAutoML200")

def main():
    logger.info("Executing 200-iteration training via authoritative chronological pipeline...")
    run_training()

if __name__ == "__main__":
    main()
