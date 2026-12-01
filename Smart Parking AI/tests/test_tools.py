"""
SmartPark AI - Agent Tool System Unit Tests
=============================================================================
Validates execution, inputs, outputs, error handling, and the
Human-in-the-Loop confirmation guardrails for all 8 agent tools.
=============================================================================
"""

import sys
import unittest
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.tools import (
    search_available_slots,
    check_slot_details,
    recommend_parking_slot,
    calculate_parking_fee,
    predict_parking_availability,
    create_reservation,
    cancel_reservation,
    get_user_reservations,
    execute_tool,
    AGENT_TOOLS_METADATA
)


class TestAgentToolsPhase3(unittest.TestCase):

    def test_01_tool_metadata_registry(self):
        """Verify all 8 tools are documented in the agent tool metadata."""
        self.assertEqual(len(AGENT_TOOLS_METADATA), 8)
        tool_names = {t["name"] for t in AGENT_TOOLS_METADATA}
        expected = {
            "search_available_slots",
            "check_slot_details",
            "recommend_parking_slot",
            "calculate_parking_fee",
            "predict_parking_availability",
            "create_reservation",
            "cancel_reservation",
            "get_user_reservations"
        }
        self.assertEqual(tool_names, expected)

    def test_02_tool_search_available_slots(self):
        """Test Tool 1: search_available_slots filtering."""
        res_all = search_available_slots()
        self.assertTrue(res_all["success"])
        self.assertGreater(res_all["total_found"], 0)

        # Filter by EV
        res_ev = search_available_slots(needs_ev=True)
        self.assertTrue(res_ev["success"])
        for slot in res_ev["slots"]:
            self.assertTrue(slot["has_ev_charger"])

        # Filter by Area
        res_area_b = search_available_slots(area_code="B")
        self.assertTrue(res_area_b["success"])
        for slot in res_area_b["slots"]:
            self.assertEqual(slot["area_code"], "B")

    def test_03_tool_check_slot_details(self):
        """Test Tool 2: check_slot_details for valid and invalid slots."""
        # Valid slot
        details = check_slot_details("A-01")
        self.assertTrue(details["success"])
        self.assertEqual(details["slot_number"], "A-01")
        self.assertEqual(details["area_code"], "A")
        self.assertIn("status_explanation", details)

        # Non-existent slot
        invalid = check_slot_details("Z-99")
        self.assertFalse(invalid["success"])
        self.assertIn("does not exist", invalid["error"])

    def test_04_tool_recommend_parking_slot(self):
        """Test Tool 3: recommend_parking_slot integration."""
        rec = recommend_parking_slot(duration_hours=2.0, preference="cheapest")
        self.assertTrue(rec["success"])
        self.assertIsNotNone(rec["best_slot"])
        self.assertEqual(rec["best_slot"]["area_code"], "C")

    def test_05_tool_calculate_parking_fee(self):
        """Test Tool 4: calculate_parking_fee breakdown."""
        # By slot number
        fee_info = calculate_parking_fee("A-01", duration_hours=3.0, start_hour=14)
        self.assertTrue(fee_info["success"])
        self.assertEqual(fee_info["base_hourly_rate"], 80.0)
        self.assertEqual(fee_info["total_fee"], 240.0)

        # By area code during peak hours (start_hour=9)
        fee_peak = calculate_parking_fee("B", duration_hours=2.0, start_hour=9)
        self.assertTrue(fee_peak["is_peak_hour"])
        self.assertEqual(fee_peak["total_fee"], 125.0)  # 50 * 2 * 1.25

    def test_06_tool_predict_parking_availability(self):
        """Test Tool 5: predict_parking_availability integration with Phase 2 ML."""
        pred = predict_parking_availability(area_code="A", hour=9, day_of_week=0)
        self.assertTrue(pred["success"])
        self.assertIn("predicted_occupancy_pct", pred)
        self.assertIn("predicted_available_slots", pred)
        self.assertIn(pred["crowd_level"], ["Low Traffic", "Moderate Traffic", "High Demand", "Near Full"])

    def test_07_tool_create_reservation_safety_confirmation(self):
        """
        Academic Check: create_reservation must NEVER book without explicit confirmation.
        When confirmed=False: Returns pending confirmation quote.
        When confirmed=True: Executes booking.
        """
        slot_to_book = "B-02"

        # 1. Unconfirmed request -> MUST NOT write to database
        quote = create_reservation(
            user_id=1,
            slot_number=slot_to_book,
            duration_hours=2.0,
            confirmed=False
        )
        self.assertTrue(quote["success"])
        self.assertEqual(quote["status"], "pending_confirmation")
        self.assertTrue(quote["requires_confirmation"])
        self.assertIn("Please confirm", quote["confirmation_prompt"])
        self.assertNotIn("reservation_id", quote)

        # Verify slot is STILL available in database
        slot_status_before = check_slot_details(slot_to_book)
        self.assertEqual(slot_status_before["current_status"], "available")

        # 2. Confirmed request -> Books slot
        booking = create_reservation(
            user_id=1,
            slot_number=slot_to_book,
            duration_hours=2.0,
            confirmed=True
        )
        self.assertTrue(booking["success"])
        self.assertEqual(booking["status"], "confirmed")
        self.assertFalse(booking["requires_confirmation"])
        self.assertIn("RES-", booking["reservation_code"])

        # Verify slot is now reserved
        slot_status_after = check_slot_details(slot_to_book)
        self.assertEqual(slot_status_after["current_status"], "reserved")

        # 3. Clean up by cancelling the created booking
        cancel_reservation(booking["reservation_code"], confirmed=True)

    def test_08_tool_cancel_reservation_safety_confirmation(self):
        """
        Academic Check: cancel_reservation must NEVER cancel without confirmation.
        """
        # First create a test reservation
        booking = create_reservation(user_id=1, slot_number="C-01", duration_hours=1.0, confirmed=True)
        res_code = booking["reservation_code"]

        # 1. Cancel request with confirmed=False -> Pending confirmation
        cancel_pending = cancel_reservation(reservation_code=res_code, confirmed=False)
        self.assertTrue(cancel_pending["success"])
        self.assertEqual(cancel_pending["status"], "pending_confirmation")
        self.assertTrue(cancel_pending["requires_confirmation"])

        # 2. Cancel request with confirmed=True -> Executed
        cancel_done = cancel_reservation(reservation_code=res_code, confirmed=True)
        self.assertTrue(cancel_done["success"])
        self.assertEqual(cancel_done["status"], "cancelled")

    def test_09_tool_get_user_reservations(self):
        """Test Tool 8: get_user_reservations returns booking list."""
        bookings = get_user_reservations()
        self.assertTrue(bookings["success"])
        self.assertIsInstance(bookings["reservations"], list)

    def test_10_dynamic_tool_dispatcher(self):
        """Test execute_tool handles known and unknown tools properly."""
        # Known tool
        res = execute_tool("calculate_parking_fee", {"slot_number_or_area": "C", "duration_hours": 2.0})
        self.assertTrue(res["success"])

        # Unknown tool
        unknown = execute_tool("hack_database", {})
        self.assertFalse(unknown["success"])
        self.assertIn("Unknown tool", unknown["error"])


if __name__ == "__main__":
    unittest.main()
