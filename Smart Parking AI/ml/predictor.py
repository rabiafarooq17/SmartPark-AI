"""
SmartPark AI - Runtime Parking Availability Predictor
=============================================================================
Provides reusable prediction functions using the trained Scikit-learn
Random Forest model to forecast parking occupancy and slot availability.
=============================================================================
"""

import sys
import warnings
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

warnings.filterwarnings("ignore")

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib
import pandas as pd
from config import BASE_DIR, MODELS_DIR, PARKING_AREAS

# Global cached model instance to avoid repeated disk reads
_CACHED_MODEL = None
MODEL_FILE_PATH = MODELS_DIR / "occupancy_rf_model.joblib"

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Fast area capacity lookup
AREA_CAPACITY_MAP = {area["code"]: area["total_slots"] for area in PARKING_AREAS}
AREA_NAME_MAP = {area["code"]: area["name"] for area in PARKING_AREAS}


def load_occupancy_model():
    """
    Loads and caches the trained Random Forest pipeline from disk.
    """
    global _CACHED_MODEL
    if _CACHED_MODEL is None:
        if not MODEL_FILE_PATH.exists():
            raise FileNotFoundError(
                f"Trained model not found at {MODEL_FILE_PATH}. Run 'python ml/train_model.py' first."
            )
        _CACHED_MODEL = joblib.load(MODEL_FILE_PATH)
    return _CACHED_MODEL


def predict_parking_occupancy(
    area_code: str,
    hour: int,
    day_of_week: Optional[int] = None,
    is_weekend: Optional[int] = None,
    weather: str = "Clear",
    total_slots: Optional[int] = None
) -> Dict[str, Any]:
    """
    Predicts parking occupancy rate and available spaces for a specific parking area and time.
    
    Parameters:
        area_code: 'A', 'B', 'C', or 'D'
        hour: Hour of day (0 to 23)
        day_of_week: 0 (Monday) to 6 (Sunday). Defaults to current day.
        is_weekend: 1 if Saturday or Sunday, else 0. Computed automatically if None.
        weather: 'Clear', 'Rainy', or 'Cloudy' (defaults to 'Clear')
        total_slots: Physical capacity. Automatically retrieved from config if None.
        
    Returns:
        dict containing predicted rates, slot counts, crowd level, and natural explanation.
    """
    area_code = str(area_code).upper().strip()
    
    # Validate and default total slots
    if total_slots is None:
        total_slots = AREA_CAPACITY_MAP.get(area_code, 10)
    
    # Validate hour range
    hour = max(0, min(23, int(hour)))
    
    # Default temporal features if omitted
    now = datetime.now()
    if day_of_week is None:
        day_of_week = now.weekday()
    else:
        day_of_week = max(0, min(6, int(day_of_week)))
        
    if is_weekend is None:
        is_weekend = 1 if day_of_week in [5, 6] else 0

    weather = weather.capitalize() if weather in ["Clear", "Rainy", "Cloudy"] else "Clear"

    # Construct feature DataFrame matching pipeline input schema
    input_df = pd.DataFrame([{
        "hour_of_day": hour,
        "day_of_week": day_of_week,
        "is_weekend": is_weekend,
        "area_code": area_code,
        "weather_condition": weather,
        "total_slots": total_slots
    }])

    # Run Model Inference
    model = load_occupancy_model()
    raw_prediction = float(model.predict(input_df)[0])

    # Enforce realistic bounds (0.0% to 100.0%)
    predicted_occupancy_rate = max(0.0, min(1.0, raw_prediction))
    predicted_occupancy_pct = round(predicted_occupancy_rate * 100, 1)

    # Calculate exact integer slot counts (Strict Capacity Bounds)
    predicted_occupied_slots = int(round(predicted_occupancy_rate * total_slots))
    predicted_occupied_slots = max(0, min(total_slots, predicted_occupied_slots))
    predicted_available_slots = max(0, total_slots - predicted_occupied_slots)

    # Determine Crowd Traffic Level for UI & Agent Communication
    if predicted_occupancy_pct < 35.0:
        crowd_level = "Low Traffic"
        traffic_badge = "success"
    elif predicted_occupancy_pct < 70.0:
        crowd_level = "Moderate Traffic"
        traffic_badge = "info"
    elif predicted_occupancy_pct < 88.0:
        crowd_level = "High Demand"
        traffic_badge = "warning"
    else:
        crowd_level = "Near Full"
        traffic_badge = "danger"

    is_peak = (8 <= hour <= 10) or (17 <= hour <= 20)
    area_name = AREA_NAME_MAP.get(area_code, f"Area {area_code}")
    day_name = DAY_NAMES[day_of_week]

    explanation = (
        f"At {hour:02d}:00 on {day_name}, {area_name} is projected to be "
        f"{predicted_occupancy_pct}% occupied ({crowd_level}). "
        f"Approximately {predicted_available_slots} of {total_slots} slots should be free."
    )

    return {
        "success": True,
        "area_code": area_code,
        "area_name": area_name,
        "hour": hour,
        "day_of_week": day_of_week,
        "day_name": day_name,
        "is_weekend": bool(is_weekend),
        "weather": weather,
        "total_slots": total_slots,
        "predicted_occupancy_rate": round(predicted_occupancy_rate, 4),
        "predicted_occupancy_pct": predicted_occupancy_pct,
        "predicted_occupied_slots": predicted_occupied_slots,
        "predicted_available_slots": predicted_available_slots,
        "crowd_level": crowd_level,
        "traffic_badge": traffic_badge,
        "is_peak_hour": is_peak,
        "explanation": explanation
    }


def compare_all_areas_at_time(
    hour: int,
    day_of_week: Optional[int] = None,
    weather: str = "Clear"
) -> List[Dict[str, Any]]:
    """
    Compares predicted availability across all 4 parking areas simultaneously.
    Ranks them from least crowded to most crowded.
    Useful for AI Agent recommendations: "Which area is least crowded?"
    """
    results = []
    for area in PARKING_AREAS:
        pred = predict_parking_occupancy(
            area_code=area["code"],
            hour=hour,
            day_of_week=day_of_week,
            weather=weather,
            total_slots=area["total_slots"]
        )
        results.append(pred)

    # Sort from least crowded (highest available slots or lowest occupancy pct) to most crowded
    results.sort(key=lambda x: x["predicted_occupancy_pct"])
    return results


if __name__ == "__main__":
    print("Testing SmartPark AI Availability Predictor...\n")
    sample = predict_parking_occupancy(area_code="A", hour=9, day_of_week=0, weather="Clear")
    print(f"Sample Prediction for Area A at 09:00 AM (Monday):")
    print(f"  Occupancy: {sample['predicted_occupancy_pct']}% ({sample['crowd_level']})")
    print(f"  Available Slots: {sample['predicted_available_slots']} / {sample['total_slots']}")
    print(f"  Explanation: {sample['explanation']}")

    print("\nComparing all parking areas at 17:00 (Evening Rush):")
    comparison = compare_all_areas_at_time(hour=17, day_of_week=2, weather="Clear")
    for r in comparison:
        print(f"  Area {r['area_code']} ({r['area_name']}): {r['predicted_occupancy_pct']}% occupied ({r['predicted_available_slots']} slots free)")
