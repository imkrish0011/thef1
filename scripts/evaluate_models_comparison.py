"""Comprehensive Multi-Model Benchmark & Event-Grouped Chronological Validation.
Benchmarks HistGradientBoosting, GradientBoosting, and the HistoricalCircuitDriverBaseline
under the exact same leakage-free feature/data pipeline. LightGBM and XGBoost are declared
registry candidates but are NOT benchmarked by this protocol and receive no performance claims.
Strict chronological event-grouped splits:
  - Train: 2021-2023 (13,412 clean laps)
  - Validation: 2024 (10,286 clean laps)
  - Held-Out Test: 2025 (19,951 clean laps)
  - Forward Test: 2026 (9,438 clean laps)
Reports MAE, RMSE, R2, Median Absolute Error, and breakdowns by circuit, compound, driver, and season.

Champion selection is data-driven: lowest 2024 validation median absolute error,
tie-broken by lower 2024 validation MAE and lower measured fit time. 2025/2026
scores are excluded from selection entirely.
"""
import os
import sys
import json
import time
import logging
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score, median_absolute_error
from sklearn.ensemble import HistGradientBoostingRegressor, GradientBoostingRegressor

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from ml.src.f1_strategy.config import PROCESSED_DIR, MODELS_DIR, FEATURES_DIR, CIRCUIT_DATABASE
from ml.src.f1_strategy.features.builder import FeatureBuilder, FEATURE_COLUMNS, TARGET_COLUMN

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ModelComparison")

class HistoricalCircuitDriverBaseline:
    """Non-ML empirical baseline: predicts circuit baseline pace adjusted for fuel and tyre age."""
    def __init__(self):
        self.circuit_pace = {}
        self.global_median = 90.0

    def fit(self, X_train, y_train):
        train_df = X_train.copy()
        train_df["y"] = y_train
        self.circuit_pace = train_df.groupby("circuit_encoded")["y"].median().to_dict()
        self.global_median = float(np.median(y_train))

    def predict(self, X):
        preds = []
        for _, row in X.iterrows():
            circ = row["circuit_encoded"]
            base = self.circuit_pace.get(circ, self.global_median)
            tyre_penalty = 0.05 * row["tyre_life"]
            fuel_penalty = row["fuel_penalty_s"]
            preds.append(base + tyre_penalty - fuel_penalty)
        return np.array(preds)

def evaluate_metrics(y_true, y_pred, label=""):
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    med_ae = float(median_absolute_error(y_true, y_pred))
    mean_val = float(np.mean(y_true))
    rel_acc = float((1.0 - (mae / mean_val)) * 100.0) if mean_val > 0 else 0.0
    return {
        "mae_s": round(mae, 4),
        "rmse_s": round(rmse, 4),
        "r2_score": round(r2, 4),
        "median_ae_s": round(med_ae, 4),
        "relative_accuracy_pct": round(rel_acc, 2),
        "samples": len(y_true)
    }

def run_benchmark():
    logger.info("================================================================================")
    logger.info("   F1 MULTI-MODEL BENCHMARK & EVENT-GROUPED CHRONOLOGICAL VALIDATION            ")
    logger.info("================================================================================")

    parquet_path = PROCESSED_DIR / "all_authentic_races_cleaned.parquet"
    if not parquet_path.exists():
        parquet_path = PROCESSED_DIR / "f1_catalyst_training_data.parquet"
    df = pd.read_parquet(parquet_path)
    logger.info(f"Loaded dataset: {len(df):,} total records from {parquet_path.name}.")

    clean_mask = df["is_clean_green_lap"] == True
    clean_df = df[clean_mask].copy()
    logger.info(f"Clean green-flag racing laps: {len(clean_df):,}")

    # 1. Event-Grouped Chronological Splits
    train_mask = clean_df["season"].isin([2021, 2022, 2023])
    val_mask = clean_df["season"] == 2024
    test_mask = clean_df["season"] == 2025
    forward_mask = clean_df["season"] == 2026

    train_data = clean_df[train_mask].copy()
    val_data = clean_df[val_mask].copy()
    test_data = clean_df[test_mask].copy()
    forward_data = clean_df[forward_mask].copy()

    # Fit mappings strictly on training partition
    feature_builder = FeatureBuilder()
    feature_builder.fit_mappings(train_data)

    logger.info(f"\nChronological Event Splits:")
    logger.info(f"  • TRAIN (2021-2023):        {len(train_data):,} laps across {train_data.groupby(['season', 'round']).ngroups} Grand Prix")
    logger.info(f"  • VALIDATION (2024):        {len(val_data):,} laps across {val_data.groupby(['season', 'round']).ngroups} Grand Prix")
    logger.info(f"  • HELD-OUT TEST (2025):     {len(test_data):,} laps across {test_data.groupby(['season', 'round']).ngroups} Grand Prix (UNTOUCHED)")
    logger.info(f"  • FORWARD TEST (2026):      {len(forward_data):,} laps across {forward_data.groupby(['season', 'round']).ngroups} Grand Prix")

    X_train_df, y_train = feature_builder.prepare_dataset(train_data, filter_clean_laps=False)
    X_val_df, y_val = feature_builder.prepare_dataset(val_data, filter_clean_laps=False)
    X_test_df, y_test = feature_builder.prepare_dataset(test_data, filter_clean_laps=False)
    X_fwd_df, y_fwd = feature_builder.prepare_dataset(forward_data, filter_clean_laps=False)

    X_train = X_train_df[FEATURE_COLUMNS]
    X_val = X_val_df[FEATURE_COLUMNS]
    X_test = X_test_df[FEATURE_COLUMNS]
    X_fwd = X_fwd_df[FEATURE_COLUMNS]

    # 2. Candidate Models to Evaluate
    models = {
        "Historical_Pace_Baseline": HistoricalCircuitDriverBaseline(),
        "HistGradientBoosting": HistGradientBoostingRegressor(
            max_iter=200, learning_rate=0.045, max_depth=7, min_samples_leaf=15, l2_regularization=0.1, random_state=42
        ),
        "GradientBoosting": GradientBoostingRegressor(
            n_estimators=100, learning_rate=0.06, max_depth=5, min_samples_leaf=15, random_state=42
        )
    }

    benchmark_results = {}
    fitted_models = {}

    for name, model in models.items():
        logger.info(f"\n--- Training {name} ---")
        t0 = time.time()
        model.fit(X_train, y_train)
        fit_time = round(time.time() - t0, 2)
        fitted_models[name] = model

        # Evaluate on Validation (2024), Held-Out (2025), and Forward (2026)
        val_pred = model.predict(X_val)
        test_pred = model.predict(X_test)
        fwd_pred = model.predict(X_fwd)

        val_metrics = evaluate_metrics(y_val, val_pred)
        test_metrics = evaluate_metrics(y_test, test_pred)
        fwd_metrics = evaluate_metrics(y_fwd, fwd_pred)

        benchmark_results[name] = {
            "fit_time_s": fit_time,
            "validation_2024": val_metrics,
            "held_out_test_2025": test_metrics,
            "forward_test_2026": fwd_metrics
        }

        logger.info(f"  • Fit Time:                {fit_time}s")
        logger.info(f"  • 2024 Val MAE:            {val_metrics['mae_s']}s (R²: {val_metrics['r2_score']}, MedAE: {val_metrics['median_ae_s']}s)")
        logger.info(f"  • 2025 Held-Out Test MAE:  {test_metrics['mae_s']}s (R²: {test_metrics['r2_score']}, MedAE: {test_metrics['median_ae_s']}s)")
        logger.info(f"  • 2026 Forward Test MAE:   {fwd_metrics['mae_s']}s (R²: {fwd_metrics['r2_score']})")

    # 3. Select champion strictly on the declared 2024 validation criterion.
    #    Primary: lowest validation median AE; tie-breaks: lower MAE, then fit time.
    #    Held-out 2025 and forward 2026 scores are never consulted for selection.
    selection_protocol = {
        "selection_partition": "validation_2024",
        "primary_criterion": "Lowest median absolute error on the 2024 validation partition",
        "primary_criterion_rationale": (
            "Median absolute error reflects typical green-flag lap fidelity and is less "
            "dominated by wet-weather and race-specific outlier tails than MAE."
        ),
        "tie_breakers": ["Lower 2024 validation MAE", "Lower measured fit time"],
        "excluded_from_selection": ["held_out_test_2025", "forward_test_2026"]
    }
    champion_name = min(
        benchmark_results,
        key=lambda name: (
            benchmark_results[name]["validation_2024"]["median_ae_s"],
            benchmark_results[name]["validation_2024"]["mae_s"],
            benchmark_results[name]["fit_time_s"]
        )
    )
    champion_model = fitted_models[champion_name]
    logger.info(f"\n>>> CHAMPION MODEL SELECTED: {champion_name} <<<")
    logger.info(f"    Selection criterion: validation_2024 median_ae_s = "
                f"{benchmark_results[champion_name]['validation_2024']['median_ae_s']}s")

    # 4. Detailed Breakdown of Champion Model on 2025 Held-Out Test Data
    test_preds = champion_model.predict(X_test)
    test_eval_df = test_data.copy()
    test_eval_df["pred_lap_time_s"] = test_preds
    test_eval_df["error_s"] = test_eval_df["pred_lap_time_s"] - test_eval_df["lap_time_s"]
    test_eval_df["abs_error_s"] = np.abs(test_eval_df["error_s"])

    # By Compound
    by_compound = {}
    for comp, c_group in test_eval_df.groupby("compound"):
        by_compound[str(comp).upper()] = {
            "samples": len(c_group),
            "mae_s": round(float(c_group["abs_error_s"].mean()), 3),
            "rmse_s": round(float(np.sqrt((c_group["error_s"] ** 2).mean())), 3),
            "median_ae_s": round(float(c_group["abs_error_s"].median()), 3)
        }

    # By Circuit / Event
    by_circuit = {}
    for circ, c_group in test_eval_df.groupby("event_name"):
        by_circuit[str(circ)] = {
            "samples": len(c_group),
            "mae_s": round(float(c_group["abs_error_s"].mean()), 3),
            "rmse_s": round(float(np.sqrt((c_group["error_s"] ** 2).mean())), 3)
        }

    # By Driver (Top Drivers)
    by_driver = {}
    for drv, d_group in test_eval_df.groupby("driver"):
        if len(d_group) >= 300:
            by_driver[str(drv)] = {
                "samples": len(d_group),
                "mae_s": round(float(d_group["abs_error_s"].mean()), 3),
                "median_ae_s": round(float(d_group["abs_error_s"].median()), 3)
            }

    # Error Distribution Bins
    bins = [
        {"error_bin": "< -3.0s", "count": int((test_eval_df["error_s"] < -3.0).sum()), "label": "Underprediction (> 3s)"},
        {"error_bin": "-3.0s to -1.5s", "count": int(((test_eval_df["error_s"] >= -3.0) & (test_eval_df["error_s"] < -1.5)).sum()), "label": "Moderate Under"},
        {"error_bin": "-1.5s to 0.0s", "count": int(((test_eval_df["error_s"] >= -1.5) & (test_eval_df["error_s"] < 0.0)).sum()), "label": "Close Under (within 1.5s)"},
        {"error_bin": "0.0s to +1.5s", "count": int(((test_eval_df["error_s"] >= 0.0) & (test_eval_df["error_s"] <= 1.5)).sum()), "label": "Close Over (within 1.5s)"},
        {"error_bin": "+1.5s to +3.0s", "count": int(((test_eval_df["error_s"] > 1.5) & (test_eval_df["error_s"] <= 3.0)).sum()), "label": "Moderate Over"},
        {"error_bin": "> +3.0s", "count": int((test_eval_df["error_s"] > 3.0).sum()), "label": "Overprediction (> 3s)"}
    ]

    # Save Champion Model Artifact
    joblib.dump(champion_model, MODELS_DIR / "lap_time_model.joblib")
    logger.info(f"Saved champion model artifact to: {MODELS_DIR / 'lap_time_model.joblib'}")

    # Compile Comprehensive Benchmark Metadata
    meta = {
        "champion_model": champion_name,
        "selection_protocol": selection_protocol,
        "validation_strategy": "Strict Event-Grouped Chronological Split (Train: 2021-2023, Val: 2024, Test: 2025, Fwd: 2026)",
        "intra_session_leakage_prevented": True,
        "future_data_leakage_prevented": True,
        "sample_counts": {
            "train_samples": len(X_train),
            "val_samples": len(X_val),
            "test_samples": len(X_test),
            "forward_samples": len(X_fwd)
        },
        "model_comparison": benchmark_results,
        "champion_held_out_2025": {
            "mae_s": benchmark_results[champion_name]["held_out_test_2025"]["mae_s"],
            "rmse_s": benchmark_results[champion_name]["held_out_test_2025"]["rmse_s"],
            "r2_score": benchmark_results[champion_name]["held_out_test_2025"]["r2_score"],
            "median_ae_s": benchmark_results[champion_name]["held_out_test_2025"]["median_ae_s"],
            "relative_accuracy_pct": benchmark_results[champion_name]["held_out_test_2025"]["relative_accuracy_pct"]
        },
        "performance_by_compound": by_compound,
        "performance_by_circuit": by_circuit,
        "performance_by_driver": by_driver,
        "error_distribution": bins,
        "benchmark_completed_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    }

    report_path = MODELS_DIR / "model_comparison_benchmark.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    logger.info(f"Saved comprehensive benchmark report to: {report_path}")

    return meta

if __name__ == "__main__":
    run_benchmark()
