"""
SmartPark AI - Machine Learning Unit Tests
=============================================================================
Validates dataset integrity, model serialization, prediction bounds,
and temporal trend logic (peak vs night hours).
=============================================================================
"""

import json
import sys
import unittest
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from config import DATA_DIR, MODELS_DIR
from ml.predictor import (
    load_occupancy_model,
    predict_parking_occupancy,
    compare_all_areas_at_time
)


class TestMachineLearningPhase2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.csv_path = DATA_DIR / "synthetic_occupancy.csv"
        cls.model_path = MODELS_DIR / "occupancy_rf_model.joblib"
        cls.metrics_path = MODELS_DIR / "model_metrics.json"

    def test_01_dataset_integrity(self):
        """Verify synthetic dataset exists, has required columns and valid values."""
        self.assertTrue(self.csv_path.exists(), "synthetic_occupancy.csv missing!")
        df = pd.read_csv(self.csv_path)

        expected_columns = {
            "hour_of_day", "day_of_week", "is_weekend",
            "area_code", "weather_condition", "total_slots",
            "occupied_count", "occupancy_rate"
        }
        for col in expected_columns:
            self.assertIn(col, df.columns, f"Missing expected column: {col}")

        # Check size and missing values
        self.assertGreater(len(df), 5000, "Dataset should have > 5,000 records.")
        self.assertEqual(df.isnull().sum().sum(), 0, "Dataset should have zero missing values.")

        # Check bounds
        self.assertTrue((df["occupancy_rate"] >= 0.0).all())
        self.assertTrue((df["occupancy_rate"] <= 1.0).all())
        self.assertTrue((df["hour_of_day"] >= 0).all() and (df["hour_of_day"] <= 23).all())

    def test_02_model_artifacts_and_metrics(self):
        """Verify model files and evaluation metrics pass quality thresholds."""
        self.assertTrue(self.model_path.exists(), "Trained model joblib artifact missing!")
        self.assertTrue(self.metrics_path.exists(), "model_metrics.json missing!")

        with open(self.metrics_path, "r", encoding="utf-8") as f:
            metrics = json.load(f)

        rf = metrics["metrics"]["random_forest"]
        baseline = metrics["metrics"]["baseline"]

        # Ensure Random Forest beats baseline significantly
        self.assertGreater(rf["r2_score"], 0.90, f"R^2 score {rf['r2_score']} should be > 0.90")
        self.assertLess(rf["mae"], 0.08, f"MAE {rf['mae']} should be < 0.08 (8%)")
        self.assertLess(rf["mae"], baseline["mae"], "Random Forest must have lower MAE than baseline!")

    def test_03_model_loading(self):
        """Verify model can be dynamically loaded into memory."""
        model = load_occupancy_model()
        self.assertIsNotNone(model)
        self.assertTrue(hasattr(model, "predict"), "Loaded model must have a predict method.")

    def test_04_prediction_ranges_and_capacity_bounds(self):
        """
        Verify that predictions strictly obey physical capacity limits:
        0 <= occupied_slots <= total_slots
        available_slots = total_slots - occupied_slots
        0.0% <= occupancy_pct <= 100.0%
        """
        for area in ["A", "B", "C", "D"]:
            for hr in [2, 9, 14, 18, 23]:
                result = predict_parking_occupancy(area_code=area, hour=hr, day_of_week=1)
                
                total = result["total_slots"]
                occupied = result["predicted_occupied_slots"]
                available = result["predicted_available_slots"]
                pct = result["predicted_occupancy_pct"]

                self.assertGreaterEqual(occupied, 0, "Occupied slots cannot be negative!")
                self.assertLessEqual(occupied, total, f"Occupied slots ({occupied}) exceeds total capacity ({total})!")
                self.assertEqual(occupied + available, total, "Occupied + Available must equal Total slots!")
                self.assertGreaterEqual(pct, 0.0)
                self.assertLessEqual(pct, 100.0)
                self.assertIn(result["crowd_level"], ["Low Traffic", "Moderate Traffic", "High Demand", "Near Full"])

    def test_05_peak_vs_night_trend(self):
        """
        Academic Check: The model should learn that morning commute (09:00) has
        significantly higher occupancy than late night (03:00) on weekdays.
        """
        night_pred = predict_parking_occupancy(area_code="A", hour=3, day_of_week=1)  # Tuesday 3 AM
        rush_pred = predict_parking_occupancy(area_code="A", hour=9, day_of_week=1)   # Tuesday 9 AM

        self.assertGreater(
            rush_pred["predicted_occupancy_pct"],
            night_pred["predicted_occupancy_pct"] + 40.0,
            "Morning rush hour (9 AM) occupancy should be at least 40% higher than 3 AM!"
        )

    def test_06_compare_all_areas(self):
        """Verify multi-area comparison returns all 4 areas sorted by crowd level."""
        comparison = compare_all_areas_at_time(hour=17, day_of_week=3)
        self.assertEqual(len(comparison), 4, "Should compare all 4 areas.")
        
        # Verify sorted order (least crowded first)
        for i in range(len(comparison) - 1):
            self.assertLessEqual(
                comparison[i]["predicted_occupancy_pct"],
                comparison[i + 1]["predicted_occupancy_pct"],
                "Comparison list must be sorted ascending by occupancy percentage!"
            )

    def test_07_edge_case_handling(self):
        """Verify invalid/clamped inputs are handled safely without crashing."""
        # Hour clamped to [0, 23]
        result_neg = predict_parking_occupancy(area_code="B", hour=-5)
        self.assertEqual(result_neg["hour"], 0)

        result_high = predict_parking_occupancy(area_code="B", hour=99)
        self.assertEqual(result_high["hour"], 23)

        # Lowercase area code
        result_lower = predict_parking_occupancy(area_code="c", hour=12)
        self.assertEqual(result_lower["area_code"], "C")


if __name__ == "__main__":
    unittest.main()
