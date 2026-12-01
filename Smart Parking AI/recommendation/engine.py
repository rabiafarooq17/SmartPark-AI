"""
SmartPark AI - Multi-Criteria Intelligent Recommendation Engine
=============================================================================
Selects and ranks available parking spaces based on:
1. Price & total fee for requested duration
2. Distance from the entrance (convenience)
3. Predicted availability / traffic congestion (Phase 2 ML Model)
4. User preferences (budget, EV charging, accessibility, preference style)

ACADEMIC NOTE FOR UNIVERSITY VIVA:
- This is a Multi-Criteria Decision Analysis (MCDA) Weighted Utility Model.
- Rather than a 'black box', it provides transparent, explainable scores (0-100)
  so examiners can see exactly WHY a particular slot was chosen over others.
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

from config import DEFAULT_HOURLY_RATE, PEAK_HOUR_MULTIPLIER, PEAK_HOURS, STATUS_AVAILABLE
from database.queries import get_all_slots
from ml.predictor import predict_parking_occupancy

# Weight Profiles for User Preferences
WEIGHT_PROFILES = {
    "balanced": {
        "price": 0.35,
        "distance": 0.30,
        "availability": 0.25,
        "feature": 0.10,
        "description": "Balances cost, proximity, and ease of finding space."
    },
    "cheapest": {
        "price": 0.60,
        "distance": 0.15,
        "availability": 0.15,
        "feature": 0.10,
        "description": "Prioritizes lowest total parking fee."
    },
    "closest": {
        "price": 0.15,
        "distance": 0.60,
        "availability": 0.15,
        "feature": 0.10,
        "description": "Prioritizes shortest walking distance to entrance."
    },
    "least_crowded": {
        "price": 0.15,
        "distance": 0.15,
        "availability": 0.60,
        "feature": 0.10,
        "description": "Prioritizes areas with highest predicted availability."
    }
}


def calculate_estimated_fee(hourly_rate: float, duration_hours: float, start_hour: Optional[int] = None) -> float:
    """Calculates estimated fee applying peak multipliers if applicable."""
    if start_hour is None:
        start_hour = datetime.now().hour
        
    multiplier = 1.0
    for peak_start, peak_end in PEAK_HOURS:
        if peak_start <= start_hour <= peak_end:
            multiplier = PEAK_HOUR_MULTIPLIER
            break

    total = hourly_rate * duration_hours * multiplier
    return round(total, 2)


def score_parking_slot(
    slot: Dict[str, Any],
    min_price: float,
    max_price: float,
    min_dist: float,
    max_dist: float,
    duration_hours: float,
    preference: str = "balanced",
    needs_ev: bool = False,
    needs_handicapped: bool = False,
    start_hour: Optional[int] = None
) -> Dict[str, Any]:
    """
    Computes a transparent utility score (0 to 100) for an individual slot.
    """
    weights = WEIGHT_PROFILES.get(preference.lower(), WEIGHT_PROFILES["balanced"])
    
    # 1. Price Score (Lower price = Higher score)
    hourly_rate = float(slot["hourly_rate"])
    total_fee = calculate_estimated_fee(hourly_rate, duration_hours, start_hour)
    
    if max_price > min_price:
        price_norm = 1.0 - ((hourly_rate - min_price) / (max_price - min_price))
    else:
        price_norm = 1.0
    price_score = max(0.0, min(1.0, price_norm))

    # 2. Distance Score (Closer distance = Higher score)
    distance = float(slot["distance_meters"])
    if max_dist > min_dist:
        dist_norm = 1.0 - ((distance - min_dist) / (max_dist - min_dist))
    else:
        dist_norm = 1.0
    dist_score = max(0.0, min(1.0, dist_norm))

    # 3. Predicted Availability Score (Phase 2 ML integration)
    area_code = slot["area_code"]
    try:
        if start_hour is None:
            start_hour = datetime.now().hour
        pred = predict_parking_occupancy(area_code=area_code, hour=start_hour)
        predicted_occ_rate = pred["predicted_occupancy_rate"]
        # Lower occupancy = more spaces free = higher score
        avail_score = max(0.0, min(1.0, 1.0 - predicted_occ_rate))
    except Exception:
        avail_score = 0.5  # Neutral fallback

    # 4. Feature Suitability Score
    feature_score = 1.0
    if needs_ev and not slot["has_ev_charger"]:
        feature_score *= 0.1  # Heavy penalty if user asked for EV but slot lacks it
    if needs_handicapped and not slot["is_handicapped"]:
        feature_score *= 0.1  # Heavy penalty if user asked for accessible slot

    # Duration bonus: If duration > 4 hours, economy area gets a small bump
    if duration_hours >= 4.0 and slot["area_code"] == "C":
        feature_score = min(1.0, feature_score + 0.15)

    # 5. Composite Final Score (0 to 100)
    composite = (
        (weights["price"] * price_score) +
        (weights["distance"] * dist_score) +
        (weights["availability"] * avail_score) +
        (weights["feature"] * feature_score)
    ) * 100.0

    final_score = round(max(0.0, min(100.0, composite)), 1)

    return {
        "slot_id": slot["id"],
        "slot_number": slot["slot_number"],
        "area_code": slot["area_code"],
        "area_name": slot["area_name"],
        "hourly_rate": hourly_rate,
        "total_fee": total_fee,
        "distance_meters": int(distance),
        "has_ev_charger": bool(slot["has_ev_charger"]),
        "is_handicapped": bool(slot["is_handicapped"]),
        "current_status": slot["current_status"],
        "final_score": final_score,
        "score_breakdown": {
            "price_score": round(price_score * 100, 1),
            "distance_score": round(dist_score * 100, 1),
            "availability_score": round(avail_score * 100, 1),
            "feature_score": round(feature_score * 100, 1),
            "weights_used": weights
        }
    }


def recommend_best_parking_slots(
    duration_hours: float = 2.0,
    preference: str = "balanced",
    max_budget: Optional[float] = None,
    needs_ev: bool = False,
    needs_handicapped: bool = False,
    area_code: Optional[str] = None,
    limit: int = 3,
    start_hour: Optional[int] = None
) -> Dict[str, Any]:
    """
    Main Recommendation Engine Function:
    Filters available spaces, computes multi-criteria scores, ranks them,
    and constructs a human-readable viva explanation.
    """
    duration_hours = max(0.5, float(duration_hours))
    preference = preference.lower().strip()
    if preference not in WEIGHT_PROFILES:
        preference = "balanced"

    # 1. Fetch all physically available slots
    all_available = get_all_slots(area_code=area_code, status=STATUS_AVAILABLE)

    if not all_available:
        return {
            "success": False,
            "best_slot": None,
            "ranked_slots": [],
            "message": "No available parking spaces found matching your basic criteria."
        }

    # 2. Filter strictly by hard constraints (EV, Accessibility, Budget)
    candidate_slots = []
    for s in all_available:
        if needs_ev and not s["has_ev_charger"]:
            continue
        if needs_handicapped and not s["is_handicapped"]:
            continue
            
        fee = calculate_estimated_fee(float(s["hourly_rate"]), duration_hours, start_hour=start_hour)
        if max_budget is not None and fee > float(max_budget):
            continue

        candidate_slots.append(s)

    if not candidate_slots:
        cheapest_rate = min(float(s["hourly_rate"]) for s in all_available)
        cheapest_fee = calculate_estimated_fee(cheapest_rate, duration_hours, start_hour=start_hour)
        return {
            "success": False,
            "best_slot": None,
            "ranked_slots": [],
            "message": (
                f"No slots matched your specific constraints. "
                f"(Your budget was Rs. {max_budget}, but minimum available fee for {duration_hours}h is Rs. {cheapest_fee})."
            )
        }

    # 3. Determine normalization min/max ranges from candidate pool
    prices = [float(s["hourly_rate"]) for s in candidate_slots]
    distances = [float(s["distance_meters"]) for s in candidate_slots]
    min_p, max_p = min(prices), max(prices)
    min_d, max_d = min(distances), max(distances)

    # 4. Score all candidates
    scored_slots = []
    for s in candidate_slots:
        score_data = score_parking_slot(
            slot=s,
            min_price=min_p,
            max_price=max_p,
            min_dist=min_d,
            max_dist=max_d,
            duration_hours=duration_hours,
            preference=preference,
            needs_ev=needs_ev,
            needs_handicapped=needs_handicapped,
            start_hour=start_hour
        )
        scored_slots.append(score_data)

    # 5. Rank by final score descending
    scored_slots.sort(key=lambda x: x["final_score"], reverse=True)
    best = scored_slots[0]
    top_n = scored_slots[:limit]

    # 6. Generate Natural-Language Agent Explanation
    breakdown = best["score_breakdown"]
    reasons = []
    if preference == "cheapest":
        reasons.append(f"lowest hourly rate (Rs. {best['hourly_rate']}/hr, total Rs. {best['total_fee']})")
    elif preference == "closest":
        reasons.append(f"closest distance to entrance ({best['distance_meters']}m)")
    else:
        if best["distance_meters"] <= 30:
            reasons.append(f"excellent entrance proximity ({best['distance_meters']}m)")
        elif best["hourly_rate"] <= 40:
            reasons.append(f"affordable rate of Rs. {best['hourly_rate']}/hr")
        reasons.append(f"strong availability score ({breakdown['availability_score']}/100)")

    if best["has_ev_charger"]:
        reasons.append("dedicated EV charging pedestal")

    reason_text = ", and ".join(reasons) if reasons else "optimal multi-criteria balance"
    explanation = (
        f"I recommend Slot {best['slot_number']} ({best['area_name']}) with an overall score of {best['final_score']}/100. "
        f"It was selected because of its {reason_text}. "
        f"Estimated fee for {duration_hours} hours is Rs. {best['total_fee']}."
    )

    return {
        "success": True,
        "best_slot": best,
        "ranked_slots": top_n,
        "total_candidates": len(candidate_slots),
        "preference_used": preference,
        "duration_hours": duration_hours,
        "explanation": explanation
    }


if __name__ == "__main__":
    print("Testing SmartPark AI Multi-Criteria Recommendation Engine...\n")
    res = recommend_best_parking_slots(duration_hours=3.0, preference="balanced")
    print(f"Top Recommendation: {res['best_slot']['slot_number']}")
    print(f"Explanation: {res['explanation']}")
    print("\nScore Breakdown:")
    for k, v in res['best_slot']['score_breakdown'].items():
        print(f"  {k}: {v}")
