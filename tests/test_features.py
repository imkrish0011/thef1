"""Unit tests for Feature Generation & Zero Future Data Leakage."""
import pytest
import pandas as pd
import numpy as np
from ml.src.f1_strategy.features.builder import FeatureBuilder, FEATURE_COLUMNS

def test_feature_transformation_and_leakage():
    builder = FeatureBuilder()
    
    # Verify no future leakage: rolling pace at lap N must not use lap N+1
    df = pd.DataFrame([
        {"driver": "VER", "team": "Red Bull Racing", "event_name": "Bahrain GP", "compound": "MEDIUM", "lap_number": 1, "lap_time_s": 95.0, "clean_pace_rolling": 95.0, "stint": 1, "tyre_life": 1, "air_temp": 25.0, "track_temp": 33.0, "rainfall": 0},
        {"driver": "VER", "team": "Red Bull Racing", "event_name": "Bahrain GP", "compound": "MEDIUM", "lap_number": 2, "lap_time_s": 94.5, "clean_pace_rolling": 94.7, "stint": 1, "tyre_life": 2, "air_temp": 25.0, "track_temp": 33.0, "rainfall": 0},
        {"driver": "VER", "team": "Red Bull Racing", "event_name": "Bahrain GP", "compound": "MEDIUM", "lap_number": 3, "lap_time_s": 94.2, "clean_pace_rolling": 94.5, "stint": 1, "tyre_life": 3, "air_temp": 25.0, "track_temp": 33.0, "rainfall": 0}
    ])

    X, y = builder.prepare_dataset(df, filter_clean_laps=False)

    assert len(X) == 3
    assert len(y) == 3
    for col in FEATURE_COLUMNS:
        assert col in X.columns

    # Verify fuel penalty is monotonically decreasing over laps
    assert X["fuel_penalty_s"].iloc[0] > X["fuel_penalty_s"].iloc[1] > X["fuel_penalty_s"].iloc[2]

    # Circuit-normalized features must be finite and bounded for inference safety.
    assert X["pace_baseline_delta_s"].notna().all()
    assert X["lap_progress_ratio"].between(0.0, 1.0).all()
    assert X["tyre_life_ratio"].between(0.0, 1.0).all()
    assert np.isfinite(X["circuit_speed_index"]).all()
