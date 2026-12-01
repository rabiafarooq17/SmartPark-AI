"""
SmartPark AI - Database & Concurrency Unit Tests
Validates schema integrity, seeding, foreign keys, and anti-double-booking transactions.
"""

import sqlite3
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import get_db_connection, get_db_cursor
from database.init_db import initialize_database
from database.queries import (
    get_all_areas,
    get_all_slots,
    get_slot_by_number,
    create_reservation_record,
    cancel_reservation_record,
    get_user_reservations,
    log_agent_activity,
    get_dashboard_summary
)


class TestDatabasePhase1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Force re-seed database cleanly for tests
        initialize_database(force=True)

    def test_01_tables_exist(self):
        """Verify all 6 core tables are present in SQLite."""
        expected_tables = {
            "parking_areas",
            "parking_slots",
            "users",
            "reservations",
            "occupancy_history",
            "agent_activity_logs"
        }
        with get_db_cursor() as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            found = {row["name"] for row in cursor.fetchall()}
        
        for table in expected_tables:
            self.assertIn(table, found, f"Missing expected table: {table}")

    def test_02_seed_data_counts(self):
        """Verify initial seeded areas, slots, and users."""
        areas = get_all_areas()
        self.assertEqual(len(areas), 4, "Expected exactly 4 parking areas.")

        slots = get_all_slots()
        self.assertEqual(len(slots), 44, "Expected exactly 44 total parking slots across 4 areas.")

        slot_a01 = get_slot_by_number("A-01")
        self.assertIsNotNone(slot_a01)
        self.assertEqual(slot_a01["has_ev_charger"], 1, "Slot A-01 should have an EV charger.")

    def test_03_foreign_key_enforcement(self):
        """Verify that SQLite rejects invalid foreign keys (e.g. invalid area_id)."""
        conn = get_db_connection()
        cursor = conn.cursor()
        with self.assertRaises(sqlite3.IntegrityError):
            cursor.execute("""
                INSERT INTO parking_slots (slot_number, area_id, slot_type, current_status)
                VALUES ('X-99', 9999, 'standard', 'available');
            """)
            conn.commit()
        conn.close()

    def test_04_anti_double_booking_prevention(self):
        """
        Academic Requirement: Prove that overlapping reservations on the same slot are rejected.
        """
        # Find user and slot
        with get_db_cursor() as cursor:
            cursor.execute("SELECT id FROM users WHERE username = 'driver_ali';")
            user_id = cursor.fetchone()["id"]
            cursor.execute("SELECT id FROM parking_slots WHERE slot_number = 'B-01';")
            slot_id = cursor.fetchone()["id"]

        start_time = "2026-11-20 10:00:00"
        end_time = "2026-11-20 12:00:00"

        # 1. First booking succeeds
        res1 = create_reservation_record(
            user_id=user_id,
            slot_id=slot_id,
            start_time=start_time,
            end_time=end_time,
            total_hours=2.0,
            hourly_rate=50.0,
            total_fee=100.0
        )
        self.assertTrue(res1["success"])
        self.assertIn("RES-", res1["reservation_code"])

        # 2. Conflicting overlapping booking (11:00 to 13:00) must fail
        with self.assertRaises(ValueError) as ctx:
            create_reservation_record(
                user_id=user_id,
                slot_id=slot_id,
                start_time="2026-11-20 11:00:00",
                end_time="2026-11-20 13:00:00",
                total_hours=2.0,
                hourly_rate=50.0,
                total_fee=100.0
            )
        self.assertIn("Collision detected", str(ctx.exception))

        # 3. Clean up by cancelling first booking
        cancel_res = cancel_reservation_record(res1["reservation_code"])
        self.assertTrue(cancel_res["success"])

    def test_05_agent_activity_logging(self):
        """Verify agent reasoning and tool executions can be logged and queried."""
        log_id = log_agent_activity(
            user_prompt="Find cheapest slot near entrance",
            agent_mode="offline",
            intent_detected="recommend_parking_slot",
            tools_called=["recommend_parking_slot"],
            tool_results={"recommended_slot": "A-01", "score": 95},
            recommendation_given="I recommend Slot A-01.",
            booking_status="info_only",
            reasoning_summary="Evaluated distance and hourly rate."
        )
        self.assertGreater(log_id, 0)

    def test_06_dashboard_summary_metrics(self):
        """Verify aggregated summary calculations."""
        summary = get_dashboard_summary()
        self.assertEqual(summary["total_slots"], 44)
        self.assertIn("occupancy_rate_pct", summary)
        self.assertGreaterEqual(summary["occupancy_rate_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
