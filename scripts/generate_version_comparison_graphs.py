"""Generate Matplotlib graphs comparing the previous and current lap-time models.

Usage:
    python scripts/generate_version_comparison_graphs.py

The source metrics are kept in data/models/version_comparison_metrics.json so the
figure can be regenerated without depending on local Git history or a GUI backend.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROOT_DIR = Path(__file__).resolve().parent.parent
METRICS_FILE = ROOT_DIR / "data" / "models" / "version_comparison_metrics.json"
OUTPUT_DIR = ROOT_DIR / "reports"
PNG_FILE = OUTPUT_DIR / "f1_model_version_comparison.png"
SVG_FILE = OUTPUT_DIR / "f1_model_version_comparison.svg"


def load_metrics() -> dict[str, Any]:
    with METRICS_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def add_value_labels(ax: plt.Axes, bars: Any, values: list[float], suffix: str = "") -> None:
    """Add compact value labels above each bar."""
    y_min, y_max = ax.get_ylim()
    offset = (y_max - y_min) * 0.018
    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + offset,
            f"{value:.2f}{suffix}",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color="#172033",
        )


def style_axis(ax: plt.Axes) -> None:
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle="--", linewidth=0.8, alpha=0.35, color="#91a0b8")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(colors="#344054")


def main() -> None:
    data = load_metrics()
    partitions = data["partitions"]
    older_version = partitions[0]["older"]["version"]
    new_version = partitions[0]["new"]["version"]
    labels = [item["label"] for item in partitions]
    x = np.arange(len(labels))
    width = 0.34

    older_color = "#94a3b8"
    new_color = "#e10600"
    background = "#f8fafc"

    fig, axes = plt.subplots(2, 2, figsize=(15, 10), facecolor=background)
    fig.subplots_adjust(top=0.84, bottom=0.12, left=0.08, right=0.97, hspace=0.42, wspace=0.25)
    fig.suptitle(
        f"F1 Lap-Time Model: v{older_version} vs v{new_version}",
        fontsize=22,
        fontweight="bold",
        color="#172033",
        x=0.08,
        ha="left",
    )
    fig.text(
        0.08,
        0.885,
        "HistGradientBoostingRegressor · identical chronological partitions · lower error / higher R² is better",
        fontsize=11,
        color="#667085",
    )

    metric_specs = [
        ("mae_s", "Mean Absolute Error (seconds)", "MAE", "s", "lower"),
        ("median_ae_s", "Median Absolute Error (seconds)", "Median AE", "s", "lower"),
        ("r2_score", "R² score", "R²", "", "higher"),
    ]

    for ax, (key, title, ylabel, suffix, direction) in zip(axes.flat[:3], metric_specs):
        older_values = [item["older"][key] for item in partitions]
        new_values = [item["new"][key] for item in partitions]
        older_bars = ax.bar(x - width / 2, older_values, width, label=f"v{older_version}", color=older_color)
        new_bars = ax.bar(x + width / 2, new_values, width, label=f"v{new_version}", color=new_color)
        add_value_labels(ax, older_bars, older_values, suffix)
        add_value_labels(ax, new_bars, new_values, suffix)
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color="#172033", pad=12)
        ax.set_ylabel(ylabel, color="#475467")
        ax.set_xticks(x, labels)
        ax.set_ylim(bottom=0)
        ax.legend(frameon=False, loc="upper left", ncols=2)
        style_axis(ax)

        if direction == "lower":
            ax.text(
                0.99,
                0.96,
                "↓ better",
                transform=ax.transAxes,
                ha="right",
                va="top",
                color="#067647",
                fontsize=9,
                fontweight="bold",
            )
        else:
            ax.text(
                0.99,
                0.96,
                "↑ better",
                transform=ax.transAxes,
                ha="right",
                va="top",
                color="#067647",
                fontsize=9,
                fontweight="bold",
            )

    # The fourth panel summarizes the change directly. For error metrics,
    # negative values mean improvement; for R², positive values mean improvement.
    ax = axes.flat[3]
    change_specs = [
        ("MAE", "mae_s", "lower"),
        ("Median AE", "median_ae_s", "lower"),
        ("R²", "r2_score", "higher"),
    ]
    change_x = np.arange(len(change_specs))
    change_width = 0.18
    for index, partition in enumerate(partitions):
        changes = []
        for _, key, _ in change_specs:
            old = partition["older"][key]
            new = partition["new"][key]
            changes.append((new - old) / old * 100)
        bars = ax.bar(change_x + (index - 1.5) * change_width, changes, change_width, label=partition["label"].replace("\n", " "))
        for bar, value in zip(bars, changes):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + (0.7 if value >= 0 else -1.4),
                f"{value:+.1f}%",
                ha="center",
                va="bottom" if value >= 0 else "top",
                fontsize=7.5,
                fontweight="bold",
                color="#172033",
            )
    ax.axhline(0, color="#475467", linewidth=1)
    ax.set_title("Change from older to new version", loc="left", fontsize=13, fontweight="bold", color="#172033", pad=12)
    ax.set_ylabel("Relative change (%)")
    ax.set_xticks(change_x, [spec[0] for spec in change_specs])
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.text(0.99, 0.96, "errors: ↓  ·  R²: ↑", transform=ax.transAxes, ha="right", va="top", color="#067647", fontsize=9, fontweight="bold")
    style_axis(ax)

    feature_old = partitions[0]["older"]["feature_count"]
    feature_new = partitions[0]["new"]["feature_count"]
    samples = sum(item["new"]["samples"] for item in partitions)
    fig.text(
        0.08,
        0.045,
        f"New model: {feature_old} → {feature_new} features  |  {samples:,} evaluated laps across four chronological partitions  |  Source: {METRICS_FILE.relative_to(ROOT_DIR)}",
        fontsize=9,
        color="#667085",
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PNG_FILE, dpi=180, facecolor=fig.get_facecolor())
    fig.savefig(SVG_FILE, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Wrote {PNG_FILE}")
    print(f"Wrote {SVG_FILE}")


if __name__ == "__main__":
    main()
