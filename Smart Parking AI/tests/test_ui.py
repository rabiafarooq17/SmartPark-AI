"""
SmartPark AI - Phase 5 UI & Visual Analytics Test Suite
Verifies styling, component generation, dashboard queries, and Streamlit view dependencies.
"""

import sys
import unittest
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ui.styles import CUSTOM_CSS
from ui.components import render_status_badge
from ui.visual_map import render_slot_tile
from database.queries import (
    get_dashboard_summary, 
    get_all_slots, 
    update_slot_status, 
    get_recent_activity_logs,
    get_user_reservations
)
from recommendation.engine import recommend_best_parking_slots
from ml.predictor import predict_parking_occupancy, compare_all_areas_at_time


class TestPhase5UserInterface(unittest.TestCase):
    """Unit tests for Phase 5 UI components, styling, and data rendering."""

    def test_01_styles_css_defined(self):
        """Verify CUSTOM_CSS contains core SaaS theme rules."""
        self.assertIsInstance(CUSTOM_CSS, str)
        self.assertIn("metric-card", CUSTOM_CSS)
        self.assertIn("badge-available", CUSTOM_CSS)
        self.assertIn("slot-tile", CUSTOM_CSS)
        self.assertIn("chat-bubble", CUSTOM_CSS)

    def test_02_status_badges(self):
        """Verify render_status_badge produces valid HTML badges."""
        badge_avail = render_status_badge("available")
        self.assertIn("badge-available", badge_avail)
        self.assertIn("Available", badge_avail)

        badge_occ = render_status_badge("occupied")
        self.assertIn("badge-occupied", badge_occ)
        self.assertIn("Occupied", badge_occ)

        badge_res = render_status_badge("reserved")
        self.assertIn("badge-reserved", badge_res)

        badge_maint = render_status_badge("maintenance")
        self.assertIn("badge-maintenance", badge_maint)

    def test_03_visual_map_slot_tile_rendering(self):
        """Verify render_slot_tile generates correct HTML with features and status."""
        slot_mock = {
            "slot_number": "D-01",
            "current_status": "available",
            "has_ev_charger": 1,
            "is_handicapped": 1
        }
        tile_html = render_slot_tile(slot_mock, is_selected=False)
        self.assertIn("D-01", tile_html)
        self.assertIn("slot-avail", tile_html)
        self.assertIn("⚡", tile_html)
        self.assertIn("♿", tile_html)

        # Occupied slot without EV
        slot_occ = {
            "slot_number": "B-03",
            "current_status": "occupied",
            "has_ev_charger": 0,
            "is_handicapped": 0
        }
        tile_occ_html = render_slot_tile(slot_occ, is_selected=True)
        self.assertIn("B-03", tile_occ_html)
        self.assertIn("slot-occ", tile_occ_html)
        self.assertIn("transform: scale(1.05)", tile_occ_html)

    def test_04_dashboard_metrics_data_integrity(self):
        """Verify dashboard summary queries compute valid numeric totals."""
        summary = get_dashboard_summary()
        self.assertIn("total_slots", summary)
        self.assertIn("available_slots", summary)
        self.assertIn("occupied_slots", summary)
        self.assertIn("reserved_slots", summary)

        self.assertGreaterEqual(summary["total_slots"], 40)
        total_calculated = (
            summary["available_slots"] + 
            summary["occupied_slots"] + 
            summary["reserved_slots"] + 
            summary.get("maintenance_slots", 0)
        )
        self.assertEqual(summary["total_slots"], total_calculated)

    def test_05_recommendation_integration_for_ui(self):
        """Verify recommendation engine returns structured data ready for UI cards."""
        res = recommend_best_parking_slots(duration_hours=2.0, preference="balanced", limit=3)
        self.assertTrue(res.get("success"))
        ranked = res.get("ranked_slots", [])
        self.assertIsInstance(ranked, list)
        self.assertGreater(len(ranked), 0)

        top_rec = ranked[0]
        self.assertIn("final_score", top_rec)
        self.assertIn("score_breakdown", top_rec)
        self.assertIn("total_fee", top_rec)
        self.assertIn("explanation", res)

    def test_06_prediction_integration_for_charts(self):
        """Verify ML predictor returns all fields required for 24-hr curves and gauge."""
        pred = predict_parking_occupancy(area_code="A", hour=14, day_of_week=0)
        self.assertIn("predicted_occupancy_pct", pred)
        self.assertIn("crowd_level", pred)
        self.assertIn("predicted_occupied_slots", pred)
        self.assertIn("predicted_available_slots", pred)
        self.assertIn("explanation", pred)

        all_areas = compare_all_areas_at_time(hour=14, day_of_week=0)
        self.assertEqual(len(all_areas), 4)

    def test_07_admin_slot_status_update(self):
        """Verify admin slot update changes and restores slot state."""
        # Find a slot
        all_slots = get_all_slots()
        slot = all_slots[0]
        s_num = slot["slot_number"]
        original_status = slot["current_status"]

        # Update to maintenance
        update_slot_status(s_num, "maintenance")
        refreshed = next(s for s in get_all_slots() if s["slot_number"] == s_num)
        self.assertEqual(refreshed["current_status"], "maintenance")

        # Restore original status
        update_slot_status(s_num, original_status)
        restored = next(s for s in get_all_slots() if s["slot_number"] == s_num)
        self.assertEqual(restored["current_status"], original_status)

    def test_08_activity_logs_retrieval(self):
        """Verify recent activity logs can be read from database."""
        logs = get_recent_activity_logs(limit=10)
        self.assertIsInstance(logs, list)
        # Should not throw exception

    def test_09_streamlit_all_pages_render(self):
        """Verify app.py and all 8 sidebar navigation views render without runtime exceptions."""
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30)
        at.run()
        self.assertFalse(at.exception, f"Dashboard raised exception: {at.exception}")

        options = at.sidebar.radio[0].options
        self.assertEqual(len(options), 8)
        for idx in range(1, len(options)):
            at.sidebar.radio[0].set_value(options[idx]).run()
            self.assertFalse(at.exception, f"Page '{options[idx]}' raised exception: {at.exception}")


if __name__ == "__main__":
    unittest.main()
