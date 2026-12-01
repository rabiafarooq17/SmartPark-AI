"""
SmartPark AI - Machine Learning Model Training
=============================================================================
Algorithm: Random Forest Regressor vs Dummy Baseline
Target: Expected parking occupancy rate (0.0 to 1.0)
Features: hour_of_day, day_of_week, is_weekend, area_code, weather_condition, total_slots

ACADEMIC NOTE FOR UNIVERSITY VIVA:
- Random Forest is an ensemble learning method constructed from multiple decision trees.
- It captures non-linear relationships (e.g. morning/evening commute spikes, weekend shifts)
  that linear models fail to model accurately.
- We evaluate against a Baseline Model (Mean Predictor) to prove the ML model provides
  genuine predictive value over naive guessing.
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
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from config import BASE_DIR, DATA_DIR, MODELS_DIR


def train_occupancy_model():
    print("=" * 70)
    print("  SmartPark AI - Training Parking Occupancy Machine Learning Model")
    print("=" * 70)

    # 1. Load Dataset
    csv_path = DATA_DIR / "synthetic_occupancy.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Synthetic dataset not found at: {csv_path}. Run data/synthetic_data.py first.")

    df = pd.read_csv(csv_path)
    print(f"\n[1] Loaded dataset: {len(df):,} records from {csv_path.name}")
    print(f"    Features in dataset: {list(df.columns)}")

    # 2. Check for missing values
    missing_counts = df.isnull().sum().sum()
    print(f"[2] Missing values check: {missing_counts} missing values found.")
    if missing_counts > 0:
        df = df.dropna()
        print(f"    Dropped missing values. Remaining records: {len(df):,}")

    # 3. Define Features and Target
    feature_cols = [
        "hour_of_day",
        "day_of_week",
        "is_weekend",
        "area_code",
        "weather_condition",
        "total_slots"
    ]
    target_col = "occupancy_rate"

    X = df[feature_cols]
    y = df[target_col]

    # Categorical and numerical split
    categorical_features = ["area_code", "weather_condition"]
    numerical_features = ["hour_of_day", "day_of_week", "is_weekend", "total_slots"]

    print(f"[3] Feature matrix shape: {X.shape}, Target shape: {y.shape}")
    print(f"    Numerical features  : {numerical_features}")
    print(f"    Categorical features: {categorical_features}")

    # 4. Train/Test Split (80% training, 20% testing to prevent data leakage)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, shuffle=True
    )
    print(f"[4] Train/Test Split completed:")
    print(f"    Training samples : {len(X_train):,} (80%)")
    print(f"    Testing samples  : {len(X_test):,} (20%)")

    # 5. Preprocessing Pipeline (One-Hot Encoding for categorical variables)
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical_features),
            ("num", "passthrough", numerical_features)
        ]
    )

    # 6. Train Baseline Model (Dummy Mean Regressor)
    print("\n[5] Training Baseline Model (Dummy Mean Predictor)...")
    baseline_pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", DummyRegressor(strategy="mean"))
    ])
    baseline_pipeline.fit(X_train, y_train)
    y_pred_baseline = baseline_pipeline.predict(X_test)

    baseline_mae = float(mean_absolute_error(y_test, y_pred_baseline))
    baseline_rmse = float(np.sqrt(mean_squared_error(y_test, y_pred_baseline)))
    baseline_r2 = float(r2_score(y_test, y_pred_baseline))

    print(f"    Baseline MAE  : {baseline_mae:.4f} ({baseline_mae*100:.2f}% error)")
    print(f"    Baseline RMSE : {baseline_rmse:.4f}")
    print(f"    Baseline R^2  : {baseline_r2:.4f}")

    # 7. Train Machine Learning Model (Random Forest Regressor)
    print("\n[6] Training Random Forest Regressor (100 trees, max_depth=12)...")
    rf_pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", RandomForestRegressor(
            n_estimators=100,
            max_depth=12,
            min_samples_split=4,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        ))
    ])
    rf_pipeline.fit(X_train, y_train)
    y_pred_rf = rf_pipeline.predict(X_test)

    # Calculate actual test metrics
    rf_mae = float(mean_absolute_error(y_test, y_pred_rf))
    rf_rmse = float(np.sqrt(mean_squared_error(y_test, y_pred_rf)))
    rf_r2 = float(r2_score(y_test, y_pred_rf))

    print(f"    Random Forest MAE  : {rf_mae:.4f} ({rf_mae*100:.2f}% average error)")
    print(f"    Random Forest RMSE : {rf_rmse:.4f}")
    print(f"    Random Forest R^2  : {rf_r2:.4f} ({rf_r2*100:.2f}% variance explained)")

    # Comparison improvement
    mae_improvement = ((baseline_mae - rf_mae) / baseline_mae) * 100
    print(f"\n[7] Model Performance Comparison:")
    print(f"    MAE Error Reduction: {mae_improvement:.1f}% improvement over baseline")
    print(f"    R^2 Score          : {rf_r2:.4f} (Random Forest) vs {baseline_r2:.4f} (Baseline)")

    # 8. Extract Feature Importances
    encoder = rf_pipeline.named_steps["preprocessor"].named_transformers_["cat"]
    encoded_cat_names = encoder.get_feature_names_out(categorical_features).tolist()
    all_feature_names = encoded_cat_names + numerical_features
    importances = rf_pipeline.named_steps["regressor"].feature_importances_

    feature_importance_dict = {
        name: float(round(imp, 4))
        for name, imp in sorted(zip(all_feature_names, importances), key=lambda x: x[1], reverse=True)
    }

    print("\n[8] Top Feature Importances:")
    for feat, imp in list(feature_importance_dict.items())[:6]:
        print(f"    - {feat:<24}: {imp*100:.2f}%")

    # 9. Save Model and Evaluation Metrics
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_save_path = MODELS_DIR / "occupancy_rf_model.joblib"
    joblib.dump(rf_pipeline, model_save_path)
    print(f"\n[9] Saved trained pipeline to: {model_save_path}")

    metrics_payload = {
        "model_type": "RandomForestRegressor",
        "dataset_records": len(df),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "metrics": {
            "random_forest": {
                "mae": round(rf_mae, 4),
                "rmse": round(rf_rmse, 4),
                "r2_score": round(rf_r2, 4),
                "error_percentage": round(rf_mae * 100, 2)
            },
            "baseline": {
                "mae": round(baseline_mae, 4),
                "rmse": round(baseline_rmse, 4),
                "r2_score": round(baseline_r2, 4),
                "error_percentage": round(baseline_mae * 100, 2)
            },
            "mae_improvement_pct": round(mae_improvement, 2)
        },
        "feature_importances": feature_importance_dict,
        "feature_columns": feature_cols
    }

    metrics_path = MODELS_DIR / "model_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=4)
    print(f"[10] Saved evaluation metrics to: {metrics_path}")

    print("\n" + "=" * 70)
    print("  MODEL TRAINING COMPLETE AND VERIFIED!")
    print("=" * 70 + "\n")
    return metrics_payload


if __name__ == "__main__":
    train_occupancy_model()
