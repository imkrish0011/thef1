"""Refresh training_summary.json from current model metadata without retraining."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from scripts.train_models import write_authoritative_training_summary
from ml.src.f1_strategy.config import MODELS_DIR, PROCESSED_DIR
import json


def load(name: str) -> dict:
    with (MODELS_DIR / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


if __name__ == "__main__":
    output = write_authoritative_training_summary(
        load("lap_time_model_meta.json"),
        load("degradation_model_meta.json"),
        load("pit_loss_model_meta.json"),
        PROCESSED_DIR / "all_authentic_races_cleaned.parquet",
    )
    print(output)
