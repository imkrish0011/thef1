"""Unit tests for ML Models: Lap-Time, Degradation, and Pit-Loss."""
import pytest
from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
from ml.src.f1_strategy.models.pit_loss_model import PitLossModel

def test_degradation_model_monotonicity():
    deg_model = TyreDegradationModel()
    
    # Tyre degradation must increase with tyre age
    deg_lap5 = deg_model.predict_lap_degradation("SOFT", tyre_age=5, circuit_id="bahrain")
    deg_lap15 = deg_model.predict_lap_degradation("SOFT", tyre_age=15, circuit_id="bahrain")
    deg_lap25 = deg_model.predict_lap_degradation("SOFT", tyre_age=25, circuit_id="bahrain")

    assert deg_lap5 < deg_lap15 < deg_lap25

    # Soft wear rate should be higher than Hard wear rate
    deg_hard15 = deg_model.predict_lap_degradation("HARD", tyre_age=15, circuit_id="bahrain")
    assert deg_lap15 > deg_hard15

def test_pit_loss_sc_advantage():
    pit_model = PitLossModel()
    
    green_loss = pit_model.calculate_pit_loss("bahrain", "GREEN")
    sc_loss = pit_model.calculate_pit_loss("bahrain", "SC")

    # Safety car pit stop must be cheaper in total loss than green flag
    assert sc_loss["total_pit_loss_s"] < green_loss["total_pit_loss_s"]
    assert sc_loss["time_saved_vs_green_s"] > 5.0 # At least ~8-10s advantage

    # Stationary time should be preserved accurately
    assert green_loss["stationary_time_s"] == sc_loss["stationary_time_s"]
