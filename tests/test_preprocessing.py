"""Unit tests for Data Preprocessing and Cleaning."""
import pytest
import pandas as pd
import numpy as np
from ml.src.f1_strategy.preprocessing.cleaner import RaceDataCleaner, COMPOUND_SYNONYMS

def test_compound_normalization():
    assert COMPOUND_SYNONYMS["S"] == "SOFT"
    assert COMPOUND_SYNONYMS["SOFT"] == "SOFT"
    assert COMPOUND_SYNONYMS["M"] == "MEDIUM"
    assert COMPOUND_SYNONYMS["H"] == "HARD"
    assert COMPOUND_SYNONYMS["I"] == "INTERMEDIATE"

def test_duplicate_detection_and_cleaning(tmp_path):
    cleaner = RaceDataCleaner(raw_dir=tmp_path / "raw", processed_dir=tmp_path / "processed")
    
    # Create raw synthetic test dataframe with duplicate lap
    raw_data = pd.DataFrame([
        {
            "season": 2024, "round": 1, "driver": "ver", "driver_number": "1",
            "team": "Red Bull Racing", "lap_number": 1, "lap_time_s": 95.2,
            "stint": 1, "compound": "s", "tyre_life": 1, "track_status": "1",
            "is_accurate": True, "pit_in_s": None, "pit_out_s": None,
            "sector1_s": 30.0, "sector2_s": 40.0, "sector3_s": 25.2
        },
        # Duplicate lap
        {
            "season": 2024, "round": 1, "driver": "VER", "driver_number": "1",
            "team": "Red Bull Racing", "lap_number": 1, "lap_time_s": 95.1,
            "stint": 1, "compound": "SOFT", "tyre_life": 1, "track_status": "1",
            "is_accurate": True, "pit_in_s": None, "pit_out_s": None,
            "sector1_s": 30.0, "sector2_s": 40.0, "sector3_s": 25.1
        },
        {
            "season": 2024, "round": 1, "driver": "VER", "driver_number": "1",
            "team": "Red Bull Racing", "lap_number": 2, "lap_time_s": 94.8,
            "stint": 1, "compound": "SOFT", "tyre_life": 2, "track_status": "1",
            "is_accurate": True, "pit_in_s": None, "pit_out_s": None,
            "sector1_s": 29.9, "sector2_s": 39.9, "sector3_s": 25.0
        }
    ])

    raw_event_dir = tmp_path / "raw" / "fastf1" / "2024_R01"
    raw_event_dir.mkdir(parents=True, exist_ok=True)
    raw_data.to_parquet(raw_event_dir / "laps.parquet", index=False)

    df_clean, report = cleaner.clean_event(2024, 1)

    assert df_clean is not None
    assert len(df_clean) == 2 # 1 duplicate dropped
    assert report["duplicates_removed"] == 1
    assert df_clean["driver"].tolist() == ["VER", "VER"]
    assert df_clean["compound"].tolist() == ["SOFT", "SOFT"]
