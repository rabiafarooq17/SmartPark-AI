"""
SmartPark AI - Database Query & Transaction Helpers
Contains CRUD functions, atomic booking transactions, and anti-double-booking logic.
"""

import json
import random
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import get_db_connection, get_db_cursor
from config import STATUS_AVAILABLE, STATUS_RESERVED, STATUS_OCCUPIED, STATUS_MAINTENANCE


# ====================================================================
# Area Queries
# ====================================================================

def get_all_areas() -> List[Dict[str, Any]]:
    """Fetches all parking areas ordered by distance from entrance."""
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT id, code, name, hourly_rate, distance_meters, total_slots, description
            FROM parking_areas
            ORDER BY distance_meters ASC;
        """)
        return [dict(row) for row in cursor.fetchall()]


def get_area_by_code(code: str) -> Optional[Dict[str, Any]]:
    """Retrieves a single area by its code (e.g. 'A')."""
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM parking_areas WHERE code = ?;", (code.upper(),))
        row = cursor.fetchone()
        return dict(row) if row else None


# ====================================================================
# Slot Queries
# ====================================================================

def get_all_slots(area_code: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Returns slots joined with area details.
    Optional filters: area_code ('A', 'B', etc.), status ('available', 'occupied', etc.).
    """
    query = """
        SELECT s.id, s.slot_number, s.slot_type, s.current_status,
               s.has_ev_charger, s.is_handicapped, s.notes, s.updated_at,
               a.id AS area_id, a.code AS area_code, a.name AS area_name,
               a.hourly_rate, a.distance_meters
        FROM parking_slots s
        JOIN parking_areas a ON s.area_id = a.id
        WHERE 1=1
    """
    params = []
    if area_code:
        query += " AND a.code = ?"
        params.append(area_code.upper())
    if status:
        query += " AND s.current_status = ?"
        params.append(status.lower())

    query += " ORDER BY a.distance_meters ASC, s.slot_number ASC;"

    with get_db_cursor() as cursor:
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def get_slot_by_number(slot_number: str) -> Optional[Dict[str, Any]]:
    """Fetches detailed info for a specific slot number (e.g. 'A-01')."""
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT s.id, s.slot_number, s.slot_type, s.current_status,
                   s.has_ev_charger, s.is_handicapped, s.notes,
                   a.id AS area_id, a.code AS area_code, a.name AS area_name,
                   a.hourly_rate, a.distance_meters
            FROM parking_slots s
            JOIN parking_areas a ON s.area_id = a.id
            WHERE UPPER(s.slot_number) = ?;
        """, (slot_number.upper().strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def update_slot_status(slot_number: str, new_status: str) -> bool:
    """Updates physical slot status ('available', 'occupied', 'reserved', 'maintenance')."""
    new_status = new_status.lower().strip()
    with get_db_cursor() as cursor:
        cursor.execute("""
            UPDATE parking_slots
            SET current_status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE UPPER(slot_number) = ?;
        """, (new_status, slot_number.upper().strip()))
        return cursor.rowcount > 0


# ====================================================================
# Anti-Double-Booking & Reservation Transactions
# ====================================================================

def check_slot_has_overlap(slot_id: int, start_time: str, end_time: str) -> bool:
    """
    Anti-Double-Booking Algorithm (Academic requirement for Viva):
    Checks whether the slot already has a confirmed/active reservation that
    overlaps with the requested window [start_time, end_time].
    
    Interval overlap formula:
    Existing reservation overlaps if:
        existing.start_time < requested.end_time
        AND
        existing.end_time > requested.start_time
    """
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT id FROM reservations
            WHERE slot_id = ?
              AND status IN ('confirmed', 'active')
              AND start_time < ?
              AND end_time > ?;
        """, (slot_id, end_time, start_time))
        return cursor.fetchone() is not None


def create_reservation_record(
    user_id: int,
    slot_id: int,
    start_time: str,
    end_time: str,
    total_hours: float,
    hourly_rate: float,
    total_fee: float
) -> Dict[str, Any]:
    """
    Atomic transaction to create a reservation.
    
    Guarantees ACID properties:
    1. Checks overlap inside the transaction.
    2. Rejects if double booking is detected.
    3. Inserts reservation record.
    4. Automatically updates parking_slots.current_status to 'reserved'.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN IMMEDIATE;")

        # 1. Check slot current status
        cursor.execute("SELECT slot_number, current_status FROM parking_slots WHERE id = ?;", (slot_id,))
        slot = cursor.fetchone()
        if not slot:
            raise ValueError(f"Parking slot with ID {slot_id} does not exist.")
        
        slot_number = slot["slot_number"]
        if slot["current_status"] == STATUS_MAINTENANCE:
            raise ValueError(f"Slot {slot_number} is currently out of service for maintenance.")

        # 2. Strict overlap collision check
        cursor.execute("""
            SELECT reservation_code, start_time, end_time FROM reservations
            WHERE slot_id = ?
              AND status IN ('confirmed', 'active')
              AND start_time < ?
              AND end_time > ?;
        """, (slot_id, end_time, start_time))
        conflict = cursor.fetchone()
        if conflict:
            raise ValueError(
                f"Collision detected! Slot {slot_number} is already booked from "
                f"{conflict['start_time']} to {conflict['end_time']} (Ref: {conflict['reservation_code']})."
            )

        # 3. Generate unique reservation code
        random_suffix = random.randint(1000, 9999)
        clean_code = slot_number.replace("-", "")
        res_code = f"RES-{clean_code}-{random_suffix}"

        # 4. Insert reservation
        cursor.execute("""
            INSERT INTO reservations (
                reservation_code, user_id, slot_id, start_time, end_time,
                total_hours, hourly_rate, total_fee, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'confirmed');
        """, (res_code, user_id, slot_id, start_time, end_time, total_hours, hourly_rate, total_fee))
        res_id = cursor.lastrowid

        # 5. Update slot physical status to 'reserved'
        cursor.execute("""
            UPDATE parking_slots
            SET current_status = 'reserved', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (slot_id,))

        conn.commit()

        return {
            "success": True,
            "reservation_id": res_id,
            "reservation_code": res_code,
            "slot_number": slot_number,
            "start_time": start_time,
            "end_time": end_time,
            "total_fee": total_fee,
            "message": f"Slot {slot_number} successfully reserved under code {res_code}."
        }

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def cancel_reservation_record(reservation_code: str, user_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Cancels an active or confirmed reservation and restores the parking slot to 'available'.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN IMMEDIATE;")

        query = "SELECT id, slot_id, status FROM reservations WHERE UPPER(reservation_code) = ?"
        params = [reservation_code.upper().strip()]
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)

        cursor.execute(query, params)
        res = cursor.fetchone()
        if not res:
            raise ValueError(f"Reservation code '{reservation_code}' was not found.")

        if res["status"] == "cancelled":
            raise ValueError(f"Reservation '{reservation_code}' is already cancelled.")

        # Cancel reservation
        cursor.execute("""
            UPDATE reservations
            SET status = 'cancelled'
            WHERE id = ?;
        """, (res["id"],))

        # Check if any other active reservation exists right now on this slot
        cursor.execute("""
            SELECT id FROM reservations
            WHERE slot_id = ? AND status IN ('confirmed', 'active')
            AND datetime('now') BETWEEN start_time AND end_time;
        """, (res["slot_id"],))
        other_active = cursor.fetchone()

        if not other_active:
            cursor.execute("""
                UPDATE parking_slots
                SET current_status = 'available', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (res["slot_id"],))

        conn.commit()
        return {
            "success": True,
            "reservation_code": reservation_code,
            "message": f"Reservation {reservation_code} has been successfully cancelled. The slot is now released."
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_user_reservations(user_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns reservations joined with user, slot and area information."""
    query = """
        SELECT r.id, r.reservation_code, r.start_time, r.end_time,
               r.total_hours, r.hourly_rate, r.total_fee, r.status, r.created_at,
               u.id AS user_id, u.username, u.full_name,
               s.slot_number, s.slot_type,
               a.code AS area_code, a.name AS area_name, a.distance_meters
        FROM reservations r
        JOIN users u ON r.user_id = u.id
        JOIN parking_slots s ON r.slot_id = s.id
        JOIN parking_areas a ON s.area_id = a.id
        WHERE 1=1
    """
    params = []
    if user_id:
        query += " AND r.user_id = ?"
        params.append(user_id)
    if status:
        query += " AND r.status = ?"
        params.append(status.lower())

    query += " ORDER BY r.created_at DESC;"

    with get_db_cursor() as cursor:
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


# ====================================================================
# Agent Activity Logger
# ====================================================================

def log_agent_activity(
    user_prompt: str,
    agent_mode: str,
    intent_detected: str,
    tools_called: List[str],
    tool_results: Any,
    recommendation_given: str,
    booking_status: str,
    reasoning_summary: str,
    user_id: Optional[int] = None
) -> int:
    """
    Persists complete agent reasoning step into database for university presentation inspection.
    """
    with get_db_cursor() as cursor:
        # Validate that user_id exists if provided to satisfy FK constraint
        valid_user_id = None
        if user_id is not None:
            cursor.execute("SELECT id FROM users WHERE id = ?;", (user_id,))
            if cursor.fetchone():
                valid_user_id = user_id

        cursor.execute("""
            INSERT INTO agent_activity_logs (
                user_id, user_prompt, agent_mode, intent_detected,
                tools_called, tool_results, recommendation_given,
                booking_status, reasoning_summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            valid_user_id,
            user_prompt,
            agent_mode,
            intent_detected,
            json.dumps(tools_called) if isinstance(tools_called, list) else str(tools_called),
            json.dumps(tool_results, default=str) if isinstance(tool_results, (dict, list)) else str(tool_results),
            recommendation_given,
            booking_status,
            reasoning_summary
        ))
        return cursor.lastrowid


def get_recent_activity_logs(limit: int = 15) -> List[Dict[str, Any]]:
    """Retrieves recent agent actions for UI audit trail and presentation."""
    with get_db_cursor() as cursor:
        cursor.execute("""
            SELECT l.id, l.timestamp, l.user_prompt, l.agent_mode,
                   l.intent_detected, l.tools_called, l.tool_results,
                   l.recommendation_given, l.booking_status, l.reasoning_summary,
                   u.username, u.full_name
            FROM agent_activity_logs l
            LEFT JOIN users u ON l.user_id = u.id
            ORDER BY l.timestamp DESC
            LIMIT ?;
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]


# ====================================================================
# Dashboard & Analytics Queries
# ====================================================================

def get_dashboard_summary() -> Dict[str, Any]:
    """Returns high-level statistics for the Home Dashboard."""
    with get_db_cursor() as cursor:
        # Total slots and breakdown by status
        cursor.execute("""
            SELECT 
                COUNT(*) as total_slots,
                SUM(CASE WHEN current_status = 'available' THEN 1 ELSE 0 END) as available_slots,
                SUM(CASE WHEN current_status = 'occupied' THEN 1 ELSE 0 END) as occupied_slots,
                SUM(CASE WHEN current_status = 'reserved' THEN 1 ELSE 0 END) as reserved_slots,
                SUM(CASE WHEN current_status = 'maintenance' THEN 1 ELSE 0 END) as maintenance_slots
            FROM parking_slots;
        """)
        slot_stats = dict(cursor.fetchone())

        # Total revenue & bookings count
        cursor.execute("""
            SELECT 
                COUNT(*) as total_reservations,
                COALESCE(SUM(total_fee), 0) as total_revenue
            FROM reservations
            WHERE status != 'cancelled';
        """)
        res_stats = dict(cursor.fetchone())

        total = slot_stats["total_slots"] or 0
        occupied_or_reserved = (slot_stats["occupied_slots"] or 0) + (slot_stats["reserved_slots"] or 0)
        occupancy_rate = round((occupied_or_reserved / total * 100), 1) if total > 0 else 0.0

        return {
            "total_slots": total,
            "available_slots": slot_stats["available_slots"] or 0,
            "occupied_slots": slot_stats["occupied_slots"] or 0,
            "reserved_slots": slot_stats["reserved_slots"] or 0,
            "maintenance_slots": slot_stats["maintenance_slots"] or 0,
            "occupancy_rate_pct": occupancy_rate,
            "total_reservations": res_stats["total_reservations"],
            "total_revenue": round(res_stats["total_revenue"], 2)
        }
