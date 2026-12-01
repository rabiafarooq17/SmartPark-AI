"""
SmartPark AI - Recommendation Engine Unit Tests
=============================================================================
Validates multi-criteria scoring algorithm, preference weights,
budget filtering, and explanation generation.
=============================================================================
"""

import sys
import unittest
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from recommendation.engine import (
    calculate_estimated_fee,
    recommend_best_parking_slots,
    score_parking_slot,
    WEIGHT_PROFILES
)


class TestRecommendationEngine(unittest.TestCase):

    def test_01_preference_profiles_exist(self):
        """Verify all 4 required preference profiles exist with valid weights."""
        expected_profiles = ["balanced", "cheapest", "closest", "least_crowded"]
        for p in expected_profiles:
            self.assertIn(p, WEIGHT_PROFILES)
            weights = WEIGHT_PROFILES[p]
            total_weight = weights["price"] + weights["distance"] + weights["availability"] + weights["feature"]
            self.assertAlmostEqual(total_weight, 1.0, places=4, msg=f"Weights for {p} must sum to 1.0")

    def test_02_fee_calculation(self):
        """Verify fee calculation without and with peak multipliers."""
        # Non-peak hour (e.g. 14:00)
        fee_normal = calculate_estimated_fee(hourly_rate=50.0, duration_hours=2.0, start_hour=14)
        self.assertEqual(fee_normal, 100.0)

        # Peak hour (e.g. 9:00 AM)
        fee_peak = calculate_estimated_fee(hourly_rate=50.0, duration_hours=2.0, start_hour=9)
        self.assertEqual(fee_peak, 125.0)  # 50 * 2 * 1.25 = 125.0

    def test_03_cheapest_preference_favors_budget_area(self):
        """The 'cheapest' preference must favor Area C (Rs. 30/hr)."""
        res = recommend_best_parking_slots(duration_hours=3.0, preference="cheapest")
        self.assertTrue(res["success"])
        best = res["best_slot"]
        self.assertEqual(best["area_code"], "C", "Cheapest preference should pick budget Area C.")
        self.assertEqual(best["hourly_rate"], 30.0)

    def test_04_closest_preference_favors_entrance_area(self):
        """The 'closest' preference must favor Area A (15m from entrance)."""
        res = recommend_best_parking_slots(duration_hours=2.0, preference="closest")
        self.assertTrue(res["success"])
        best = res["best_slot"]
        self.assertEqual(best["area_code"], "A", "Closest preference should pick entrance Area A.")
        self.assertEqual(best["distance_meters"], 15)

    def test_05_ev_charging_requirement(self):
        """When needs_ev=True, recommended slot MUST have an EV charger."""
        res = recommend_best_parking_slots(duration_hours=2.0, needs_ev=True)
        self.assertTrue(res["success"])
        best = res["best_slot"]
        self.assertTrue(best["has_ev_charger"], "Recommended slot must have EV charger.")
        self.assertIn(best["area_code"], ["A", "D"])

    def test_06_budget_filtering(self):
        """Verify budget filter excludes slots exceeding max_budget."""
        # Budget of Rs. 70 for 2 hours during normal hours (only Area C at Rs. 30/hr = Rs. 60 fits)
        res = recommend_best_parking_slots(duration_hours=2.0, max_budget=70.0, start_hour=14)
        self.assertTrue(res["success"])
        self.assertEqual(res["best_slot"]["area_code"], "C")
        self.assertLessEqual(res["best_slot"]["total_fee"], 70.0)

        # Very low budget where no slot is available
        res_impossible = recommend_best_parking_slots(duration_hours=2.0, max_budget=20.0)
        self.assertFalse(res_impossible["success"])
        self.assertIsNone(res_impossible["best_slot"])
        self.assertIn("budget", res_impossible["message"].lower())

    def test_07_explanation_contains_metrics(self):
        """Verify the generated explanation contains score, area, and estimated fee."""
        res = recommend_best_parking_slots(duration_hours=2.0, preference="balanced")
        explanation = res["explanation"]
        self.assertIn("score of", explanation)
        self.assertIn("Estimated fee", explanation)
        self.assertIn("Rs.", explanation)


if __name__ == "__main__":
    unittest.main()
