"""
SmartPark AI - Machine Learning Model Evaluation & Visual Analytics
=============================================================================
Evaluates the trained Random Forest model and generates visual charts:
1. Actual vs Predicted Occupancy (Scatter plot with ideal fit line)
2. Model Performance Comparison (Random Forest vs Baseline)
3. Hourly Parking Occupancy Distribution across Areas
4. Feature Importance Ranking
=============================================================================
"""

import json
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from config import BASE_DIR, DATA_DIR, MODELS_DIR

# Directory for saving generated plot images
PLOTS_DIR = BASE_DIR / "ml" / "plots"
PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_evaluation_plots():
    print("=" * 70)
    print("  SmartPark AI - Generating Machine Learning Evaluation Plots")
    print("=" * 70)

    # 1. Load Data & Model
    csv_path = DATA_DIR / "synthetic_occupancy.csv"
    model_path = MODELS_DIR / "occupancy_rf_model.joblib"
    metrics_path = MODELS_DIR / "model_metrics.json"

    if not csv_path.exists() or not model_path.exists():
        raise FileNotFoundError("Missing synthetic dataset or trained model! Run train_model.py first.")

    df = pd.read_csv(csv_path)
    model = joblib.load(model_path)
    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    # Recreate test split
    feature_cols = ["hour_of_day", "day_of_week", "is_weekend", "area_code", "weather_condition", "total_slots"]
    X = df[feature_cols]
    y = df["occupancy_rate"]

    _, X_test, _, y_test = train_test_split(X, y, test_size=0.20, random_state=42, shuffle=True)
    y_pred = model.predict(X_test)

    # Use a clean professional style
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    plt.rcParams.update({"font.sans-serif": "Arial", "font.size": 10})

    # -------------------------------------------------------------
    # Plot 1: Actual vs Predicted Occupancy (Scatter Plot)
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.scatter(y_test * 100, y_pred * 100, alpha=0.35, color="#2563eb", edgecolors="none", s=25, label="Test Predictions")
    ax.plot([0, 100], [0, 100], color="#dc2626", linestyle="--", linewidth=2, label="Ideal Fit (y = x)")
    ax.set_title("Actual vs. Predicted Parking Occupancy Rate (%)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Actual Occupancy (%)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Predicted Occupancy (%)", fontsize=11, fontweight="bold")
    ax.set_xlim(-2, 102)
    ax.set_ylim(-2, 102)
    ax.legend(frameon=True, loc="upper left")
    
    # Text box with metrics
    rf_metrics = metrics["metrics"]["random_forest"]
    text_str = f"R² Score = {rf_metrics['r2_score']:.4f}\nMAE = {rf_metrics['error_percentage']}%\nRMSE = {rf_metrics['rmse']:.4f}"
    ax.text(0.68, 0.12, text_str, transform=ax.transAxes, fontsize=10,
            verticalalignment="bottom", bbox=dict(boxstyle="round,pad=0.5", facecolor="#f8fafc", edgecolor="#cbd5e1"))

    plt.tight_layout()
    plot1_path = PLOTS_DIR / "actual_vs_predicted.png"
    plt.savefig(plot1_path, dpi=200)
    plt.close()
    print(f"[+] Saved Chart 1: {plot1_path.name}")

    # -------------------------------------------------------------
    # Plot 2: Model Comparison (Random Forest vs Baseline)
    # -------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.5))

    models = ["Baseline (Mean)", "Random Forest"]
    mae_values = [metrics["metrics"]["baseline"]["error_percentage"], rf_metrics["error_percentage"]]
    r2_values = [max(0.0, metrics["metrics"]["baseline"]["r2_score"]), rf_metrics["r2_score"]]
    colors = ["#94a3b8", "#10b981"]

    # MAE Subplot
    bars1 = ax1.bar(models, mae_values, color=colors, width=0.5)
    ax1.set_title("Mean Absolute Error (Lower is Better)", fontsize=12, fontweight="bold")
    ax1.set_ylabel("Average Error (%)", fontsize=10)
    ax1.set_ylim(0, max(mae_values) * 1.25)
    for bar in bars1:
        yval = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2.0, yval + 0.8, f"{yval:.1f}%", ha="center", va="bottom", fontweight="bold")

    # R2 Subplot
    bars2 = ax2.bar(models, r2_values, color=colors, width=0.5)
    ax2.set_title("R² Score (Higher is Better)", fontsize=12, fontweight="bold")
    ax2.set_ylabel("R² (Variance Explained)", fontsize=10)
    ax2.set_ylim(0, 1.15)
    for bar in bars2:
        yval = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2.0, yval + 0.02, f"{yval:.4f}", ha="center", va="bottom", fontweight="bold")

    plt.suptitle("Model Evaluation: Random Forest vs. Dummy Baseline", fontsize=14, fontweight="bold", y=1.03)
    plt.tight_layout()
    plot2_path = PLOTS_DIR / "model_comparison.png"
    plt.savefig(plot2_path, dpi=200)
    plt.close()
    print(f"[+] Saved Chart 2: {plot2_path.name}")

    # -------------------------------------------------------------
    # Plot 3: Hourly Occupancy Distribution by Area
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 5))
    area_colors = {"A": "#ef4444", "B": "#3b82f6", "C": "#10b981", "D": "#8b5cf6"}
    area_names = {
        "A": "Area A (Premium Entrance)",
        "B": "Area B (Central)",
        "C": "Area C (Budget)",
        "D": "Area D (Covered / EV)"
    }

    hourly_group = df.groupby(["hour_of_day", "area_code"])["occupancy_rate"].mean().unstack()

    for col in hourly_group.columns:
        ax.plot(
            hourly_group.index,
            hourly_group[col] * 100,
            marker="o",
            markersize=4,
            linewidth=2.2,
            color=area_colors.get(col, "#333333"),
            label=area_names.get(col, col)
        )

    ax.set_title("Average Historical Parking Occupancy by Hour of Day", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Hour of Day (00:00 - 23:00)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Occupancy (%)", fontsize=11, fontweight="bold")
    ax.set_xticks(range(0, 24, 2))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 2)])
    ax.set_ylim(0, 105)
    ax.axvspan(8, 10, color="#fef08a", alpha=0.35, label="Morning Peak (8-10 AM)")
    ax.axvspan(17, 20, color="#fed7aa", alpha=0.35, label="Evening Peak (5-8 PM)")
    ax.legend(frameon=True, loc="upper right", fontsize=9)

    plt.tight_layout()
    plot3_path = PLOTS_DIR / "hourly_occupancy_pattern.png"
    plt.savefig(plot3_path, dpi=200)
    plt.close()
    print(f"[+] Saved Chart 3: {plot3_path.name}")

    # -------------------------------------------------------------
    # Plot 4: Feature Importance
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 4.5))
    feat_dict = metrics.get("feature_importances", {})
    
    # Take top 6 features
    top_features = list(feat_dict.items())[:6]
    top_features.reverse()  # For bottom-up horizontal bar
    names = [f[0].replace("_", " ").title() for f in top_features]
    scores = [f[1] * 100 for f in top_features]

    bars = ax.barh(names, scores, color="#3b82f6", height=0.6)
    ax.set_title("Random Forest - Feature Importance Ranking", fontsize=13, fontweight="bold", pad=10)
    ax.set_xlabel("Importance (%)", fontsize=11, fontweight="bold")
    ax.set_xlim(0, max(scores) * 1.20)
    for bar in bars:
        width = bar.get_width()
        ax.text(width + 1.0, bar.get_y() + bar.get_height()/2.0, f"{width:.1f}%", ha="left", va="center", fontweight="bold")

    plt.tight_layout()
    plot4_path = PLOTS_DIR / "feature_importance.png"
    plt.savefig(plot4_path, dpi=200)
    plt.close()
    print(f"[+] Saved Chart 4: {plot4_path.name}")

    print("\n[+] All 4 visual charts generated successfully in ml/plots/!")


if __name__ == "__main__":
    generate_evaluation_plots()
