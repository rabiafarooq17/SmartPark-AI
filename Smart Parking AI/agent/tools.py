"""
SmartPark AI - Agent Tool System
=============================================================================
Defines the 8 core tools callable by the AI Parking Agent:
1. search_available_slots()
2. check_slot_details()
3. recommend_parking_slot()
4. calculate_parking_fee()
5. predict_parking_availability()
6. create_reservation()
7. cancel_reservation()
8. get_user_reservations()

IMPORTANT SAFETY GUARDRAILS (University Requirement):
- Double bookings, overlapping reservations, and booking out-of-service bays
  are strictly blocked in Python code.
- State-mutating actions (create_reservation and cancel_reservation) enforce
  a Human-in-the-Loop confirmation gate (confirmed=False returns a quote and
  explicit confirmation prompt; confirmed=True executes database transaction).
=============================================================================
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    DEFAULT_HOURLY_RATE,
    PARKING_AREAS,
    PEAK_HOUR_MULTIPLIER,
    PEAK_HOURS,
    STATUS_AVAILABLE,
    STATUS_MAINTENANCE,
    STATUS_OCCUPIED,
    STATUS_RESERVED
)
from database.queries import (
    cancel_reservation_record,
    check_slot_has_overlap,
    create_reservation_record,
    get_all_areas,
    get_all_slots,
    get_dashboard_summary,
    get_slot_by_number,
    get_user_reservations as db_get_user_reservations
)
from ml.predictor import (
    compare_all_areas_at_time,
    predict_parking_occupancy
)
from recommendation.engine import (
    calculate_estimated_fee,
    recommend_best_parking_slots
)


# ====================================================================
# Tool 1: search_available_slots
# ====================================================================

def search_available_slots(
    area_code: Optional[str] = None,
    needs_ev: bool = False,
    needs_handicapped: bool = False,
    max_distance: Optional[float] = None,
    max_price: Optional[float] = None
) -> Dict[str, Any]:
    """
    Searches for currently free parking spaces matching user constraints.
    """
    area_code = area_code.upper().strip() if area_code else None
    slots = get_all_slots(area_code=area_code, status=STATUS_AVAILABLE)

    filtered = []
    for s in slots:
        if needs_ev and not s["has_ev_charger"]:
            continue
        if needs_handicapped and not s["is_handicapped"]:
            continue
        if max_distance is not None and s["distance_meters"] > float(max_distance):
            continue
        if max_price is not None and s["hourly_rate"] > float(max_price):
            continue
        filtered.append({
            "slot_number": s["slot_number"],
            "area_code": s["area_code"],
            "area_name": s["area_name"],
            "hourly_rate": s["hourly_rate"],
            "distance_meters": s["distance_meters"],
            "has_ev_charger": bool(s["has_ev_charger"]),
            "is_handicapped": bool(s["is_handicapped"]),
            "slot_type": s["slot_type"]
        })

    return {
        "success": True,
        "total_found": len(filtered),
        "area_filtered": area_code or "All Areas",
        "slots": filtered,
        "message": f"Found {len(filtered)} available parking slots matching criteria."
    }


# ====================================================================
# Tool 2: check_slot_details
# ====================================================================

def check_slot_details(slot_number: str) -> Dict[str, Any]:
    """
    Retrieves complete technical, location, and real-time status details of a specific bay.
    """
    slot_number = str(slot_number).upper().strip()
    slot = get_slot_by_number(slot_number)

    if not slot:
        return {
            "success": False,
            "slot": None,
            "error": f"Slot '{slot_number}' does not exist in SmartPark system."
        }

    status_meanings = {
        STATUS_AVAILABLE: "Free and available for immediate booking.",
        STATUS_OCCUPIED: "Currently parked by a vehicle.",
        STATUS_RESERVED: "Reserved by an active driver reservation.",
        STATUS_MAINTENANCE: "Temporarily out of service for maintenance."
    }

    return {
        "success": True,
        "slot_number": slot["slot_number"],
        "area_code": slot["area_code"],
        "area_name": slot["area_name"],
        "current_status": slot["current_status"],
        "status_explanation": status_meanings.get(slot["current_status"], slot["current_status"]),
        "hourly_rate": slot["hourly_rate"],
        "distance_meters": slot["distance_meters"],
        "slot_type": slot["slot_type"],
        "has_ev_charger": bool(slot["has_ev_charger"]),
        "is_handicapped": bool(slot["is_handicapped"]),
        "notes": slot["notes"]
    }


# ====================================================================
# Tool 3: recommend_parking_slot
# ====================================================================

def recommend_parking_slot(
    duration_hours: float = 2.0,
    preference: str = "balanced",
    max_budget: Optional[float] = None,
    needs_ev: bool = False,
    needs_handicapped: bool = False,
    area_code: Optional[str] = None
) -> Dict[str, Any]:
    """
    Intelligently ranks available bays using Multi-Criteria Decision Analysis.
    Preferences: 'balanced', 'cheapest', 'closest', 'least_crowded'.
    """
    return recommend_best_parking_slots(
        duration_hours=duration_hours,
        preference=preference,
        max_budget=max_budget,
        needs_ev=needs_ev,
        needs_handicapped=needs_handicapped,
        area_code=area_code,
        limit=3
    )


# ====================================================================
# Tool 4: calculate_parking_fee
# ====================================================================

def calculate_parking_fee(
    slot_number_or_area: str,
    duration_hours: float = 1.0,
    start_hour: Optional[int] = None
) -> Dict[str, Any]:
    """
    Computes transparent parking fee breakdown including base rate and peak-hour surcharge.
    Accepts either a slot number (e.g. 'A-01') or an area code ('A', 'B', 'C', 'D').
    """
    duration_hours = max(0.5, float(duration_hours))
    target = str(slot_number_or_area).upper().strip()

    # 1. Determine hourly rate
    hourly_rate = None
    slot = get_slot_by_number(target)
    entity_name = target

    if slot:
        hourly_rate = float(slot["hourly_rate"])
        entity_name = f"Slot {slot['slot_number']} ({slot['area_name']})"
    else:
        # Check if it's an area code
        for area in PARKING_AREAS:
            if area["code"] == target or area["name"].upper() == target:
                hourly_rate = float(area["hourly_rate"])
                entity_name = area["name"]
                break

    if hourly_rate is None:
        hourly_rate = DEFAULT_HOURLY_RATE
        entity_name = f"Standard Parking ({target})"

    # 2. Check Peak Hours
    if start_hour is None:
        start_hour = datetime.now().hour
    start_hour = max(0, min(23, int(start_hour)))

    is_peak = False
    for peak_start, peak_end in PEAK_HOURS:
        if peak_start <= start_hour <= peak_end:
            is_peak = True
            break

    multiplier = PEAK_HOUR_MULTIPLIER if is_peak else 1.0
    base_subtotal = round(hourly_rate * duration_hours, 2)
    total_fee = round(base_subtotal * multiplier, 2)
    peak_surcharge = round(total_fee - base_subtotal, 2)

    return {
        "success": True,
        "target": entity_name,
        "duration_hours": duration_hours,
        "start_hour": start_hour,
        "base_hourly_rate": hourly_rate,
        "base_subtotal": base_subtotal,
        "is_peak_hour": is_peak,
        "peak_multiplier": multiplier if is_peak else 1.0,
        "peak_surcharge": peak_surcharge,
        "total_fee": total_fee,
        "formatted_fee": f"Rs. {total_fee:.2f}",
        "explanation": (
            f"{entity_name} for {duration_hours}h: Rs. {hourly_rate}/hr "
            + (f"x {multiplier}x peak traffic surcharge = Rs. {total_fee:.2f}" if is_peak else f"= Rs. {total_fee:.2f}")
        )
    }


# ====================================================================
# Tool 5: predict_parking_availability
# ====================================================================

def predict_parking_availability(
    area_code: str,
    hour: Optional[int] = None,
    day_of_week: Optional[int] = None,
    weather: str = "Clear"
) -> Dict[str, Any]:
    """
    Queries the Scikit-learn Random Forest model (Phase 2) to forecast parking traffic.
    """
    area_code = str(area_code).upper().strip()
    if hour is None:
        hour = datetime.now().hour

    try:
        return predict_parking_occupancy(
            area_code=area_code,
            hour=hour,
            day_of_week=day_of_week,
            weather=weather
        )
    except Exception as e:
        # Graceful fallback heuristic if ML model is unavailable
        total = 10
        for a in PARKING_AREAS:
            if a["code"] == area_code:
                total = a["total_slots"]
                break
        return {
            "success": True,
            "area_code": area_code,
            "area_name": f"Area {area_code}",
            "hour": hour,
            "predicted_occupancy_pct": 50.0,
            "predicted_available_slots": int(total * 0.5),
            "total_slots": total,
            "crowd_level": "Estimated Moderate",
            "explanation": f"Model fallback: Area {area_code} predicted around 50% capacity at {hour}:00."
        }


# ====================================================================
# Tool 6: create_reservation
# ====================================================================

def create_reservation(
    user_id: int = 1,
    slot_number: str = "A-01",
    start_time: Optional[str] = None,
    duration_hours: float = 2.0,
    confirmed: bool = False
) -> Dict[str, Any]:
    """
    Reserves a parking space for a driver.
    
    SAFETY RULE:
    - If confirmed=False: Returns a reservation quote with status='pending_confirmation'.
      Never writes to database without user approval!
    - If confirmed=True: Validates collision overlaps and commits atomic database transaction.
    """
    slot_number = str(slot_number).upper().strip()
    duration_hours = max(0.5, float(duration_hours))

    # 1. Fetch slot details
    slot = get_slot_by_number(slot_number)
    if not slot:
        return {
            "success": False,
            "status": "rejected",
            "error": f"Slot '{slot_number}' does not exist in the database."
        }

    if slot["current_status"] == STATUS_MAINTENANCE:
        return {
            "success": False,
            "status": "rejected",
            "error": f"Slot {slot_number} is currently closed for maintenance."
        }

    # 2. Format start & end timestamps
    if start_time is None:
        start_dt = datetime.now()
    else:
        try:
            start_dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                start_dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
            except ValueError:
                start_dt = datetime.now()

    end_dt = start_dt + timedelta(hours=duration_hours)
    start_str = start_dt.strftime("%Y-%m-%d %H:%M:%S")
    end_str = end_dt.strftime("%Y-%m-%d %H:%M:%S")

    # 3. Check for overlapping collisions in database
    slot_id = slot["id"]
    if check_slot_has_overlap(slot_id, start_str, end_str):
        return {
            "success": False,
            "status": "rejected",
            "error": f"Collision: Slot {slot_number} already has an active booking during {start_str} to {end_str}."
        }

    # 4. Calculate final fee
    fee_data = calculate_parking_fee(slot_number, duration_hours, start_hour=start_dt.hour)
    total_fee = fee_data["total_fee"]
    hourly_rate = fee_data["base_hourly_rate"]

    # -------------------------------------------------------------
    # Human-in-the-Loop Confirmation Gate (Safety Protocol)
    # -------------------------------------------------------------
    if not confirmed:
        return {
            "success": True,
            "status": "pending_confirmation",
            "requires_confirmation": True,
            "action": "create_reservation",
            "slot_number": slot_number,
            "area_name": slot["area_name"],
            "start_time": start_str,
            "end_time": end_str,
            "duration_hours": duration_hours,
            "total_fee": total_fee,
            "confirmation_prompt": (
                f"Please confirm your booking: Slot {slot_number} ({slot['area_name']}) "
                f"from {start_str} to {end_str} ({duration_hours}h). "
                f"Total estimated fee: Rs. {total_fee:.2f}. "
                f"Would you like me to proceed with this reservation? (Reply 'Yes' or 'Confirm')"
            )
        }

    # 5. User confirmed -> Execute atomic transaction in SQLite
    try:
        db_res = create_reservation_record(
            user_id=user_id,
            slot_id=slot_id,
            start_time=start_str,
            end_time=end_str,
            total_hours=duration_hours,
            hourly_rate=hourly_rate,
            total_fee=total_fee
        )
        return {
            "success": True,
            "status": "confirmed",
            "requires_confirmation": False,
            "reservation_id": db_res["reservation_id"],
            "reservation_code": db_res["reservation_code"],
            "slot_number": slot_number,
            "start_time": start_str,
            "end_time": end_str,
            "duration_hours": duration_hours,
            "total_fee": total_fee,
            "message": f"Reservation confirmed! Your booking code is {db_res['reservation_code']}."
        }
    except Exception as e:
        return {
            "success": False,
            "status": "error",
            "error": f"Failed to complete reservation: {str(e)}"
        }


# ====================================================================
# Tool 7: cancel_reservation
# ====================================================================

def cancel_reservation(
    reservation_code: str,
    user_id: Optional[int] = None,
    confirmed: bool = False
) -> Dict[str, Any]:
    """
    Cancels an active reservation and frees up the physical slot.
    
    SAFETY RULE:
    - If confirmed=False: Returns pending confirmation prompt.
    - If confirmed=True: Executes cancellation transaction in SQLite.
    """
    reservation_code = str(reservation_code).upper().strip()

    # 1. Lookup reservation
    user_bookings = db_get_user_reservations(user_id=user_id)
    target_res = None
    for b in user_bookings:
        if b["reservation_code"].upper() == reservation_code:
            target_res = b
            break

    if not target_res:
        # Also check across all users if admin/guest
        all_bookings = db_get_user_reservations()
        for b in all_bookings:
            if b["reservation_code"].upper() == reservation_code:
                target_res = b
                break

    if not target_res:
        return {
            "success": False,
            "status": "not_found",
            "error": f"Reservation code '{reservation_code}' was not found in active records."
        }

    if target_res["status"] == "cancelled":
        return {
            "success": False,
            "status": "already_cancelled",
            "error": f"Reservation {reservation_code} is already cancelled."
        }

    # -------------------------------------------------------------
    # Human-in-the-Loop Confirmation Gate (Safety Protocol)
    # -------------------------------------------------------------
    if not confirmed:
        return {
            "success": True,
            "status": "pending_confirmation",
            "requires_confirmation": True,
            "action": "cancel_reservation",
            "reservation_code": reservation_code,
            "slot_number": target_res["slot_number"],
            "start_time": target_res["start_time"],
            "end_time": target_res["end_time"],
            "total_fee": target_res["total_fee"],
            "confirmation_prompt": (
                f"Please confirm cancellation: Are you sure you want to cancel reservation "
                f"{reservation_code} for Slot {target_res['slot_number']}? "
                f"(Reply 'Yes' or 'Confirm' to proceed)."
            )
        }

    # 2. User confirmed -> Execute cancellation transaction
    try:
        db_res = cancel_reservation_record(reservation_code, user_id=user_id)
        return {
            "success": True,
            "status": "cancelled",
            "requires_confirmation": False,
            "reservation_code": reservation_code,
            "slot_number": target_res["slot_number"],
            "message": f"Reservation {reservation_code} has been successfully cancelled. The slot has been released."
        }
    except Exception as e:
        return {
            "success": False,
            "status": "error",
            "error": f"Cancellation failed: {str(e)}"
        }


# ====================================================================
# Tool 8: get_user_reservations
# ====================================================================

def get_user_reservations(
    user_id: Optional[int] = None,
    status: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fetches booking history and active reservations for a driver.
    """
    records = db_get_user_reservations(user_id=user_id, status=status)
    return {
        "success": True,
        "count": len(records),
        "user_id": user_id,
        "status_filter": status or "All",
        "reservations": records
    }


# ====================================================================
# Tool Registry Metadata (For LLM & Agent Invocation in Phase 4)
# ====================================================================

AGENT_TOOLS_METADATA = [
    {
        "name": "search_available_slots",
        "description": "Searches for currently free parking spaces matching area, EV, accessibility, distance, or price filters.",
        "parameters": {
            "type": "object",
            "properties": {
                "area_code": {"type": "string", "description": "Optional area code ('A', 'B', 'C', 'D')"},
                "needs_ev": {"type": "boolean", "description": "Whether an EV charging pedestal is required"},
                "needs_handicapped": {"type": "boolean", "description": "Whether disabled accessibility is required"},
                "max_distance": {"type": "number", "description": "Maximum walking distance to entrance in meters"},
                "max_price": {"type": "number", "description": "Maximum hourly rate in Rs."}
            }
        }
    },
    {
        "name": "check_slot_details",
        "description": "Inspects real-time physical status, rate, distance, and features of a specific slot (e.g. 'A-01').",
        "parameters": {
            "type": "object",
            "properties": {
                "slot_number": {"type": "string", "description": "The slot identifier, e.g., 'A-01'"}
            },
            "required": ["slot_number"]
        }
    },
    {
        "name": "recommend_parking_slot",
        "description": "Uses Multi-Criteria Decision Analysis to rank and recommend the best parking slot based on cost, distance, ML availability, and preferences.",
        "parameters": {
            "type": "object",
            "properties": {
                "duration_hours": {"type": "number", "description": "Expected stay duration in hours (e.g. 2.0)"},
                "preference": {"type": "string", "enum": ["balanced", "cheapest", "closest", "least_crowded"], "description": "User preference style"},
                "max_budget": {"type": "number", "description": "Maximum acceptable total fee in Rs."},
                "needs_ev": {"type": "boolean", "description": "Require EV charging"},
                "needs_handicapped": {"type": "boolean", "description": "Require accessible parking"},
                "area_code": {"type": "string", "description": "Limit to specific parking area code ('A', 'B', 'C', 'D')"}
            }
        }
    },
    {
        "name": "calculate_parking_fee",
        "description": "Calculates estimated fee for a parking slot or area given duration and time of day, including peak hour surcharges.",
        "parameters": {
            "type": "object",
            "properties": {
                "slot_number_or_area": {"type": "string", "description": "Slot identifier (e.g. 'A-01') or Area Code (e.g. 'A')"},
                "duration_hours": {"type": "number", "description": "Stay length in hours"},
                "start_hour": {"type": "integer", "description": "Arrival hour (0 to 23)"}
            },
            "required": ["slot_number_or_area"]
        }
    },
    {
        "name": "predict_parking_availability",
        "description": "Queries the Scikit-learn Random Forest model to forecast parking occupancy percentage and free spaces.",
        "parameters": {
            "type": "object",
            "properties": {
                "area_code": {"type": "string", "description": "Area code ('A', 'B', 'C', 'D')"},
                "hour": {"type": "integer", "description": "Hour of day (0 to 23)"},
                "day_of_week": {"type": "integer", "description": "0=Monday to 6=Sunday"},
                "weather": {"type": "string", "enum": ["Clear", "Rainy", "Cloudy"], "description": "Weather condition"}
            },
            "required": ["area_code"]
        }
    },
    {
        "name": "create_reservation",
        "description": "Creates a parking reservation. Enforces confirmation gate (confirmed=False returns quote; confirmed=True commits booking).",
        "parameters": {
            "type": "object",
            "properties": {
                "slot_number": {"type": "string", "description": "Slot to reserve, e.g. 'A-01'"},
                "duration_hours": {"type": "number", "description": "Duration in hours"},
                "start_time": {"type": "string", "description": "Start datetime 'YYYY-MM-DD HH:MM:SS'"},
                "confirmed": {"type": "boolean", "description": "Whether user explicitly confirmed the reservation"}
            },
            "required": ["slot_number"]
        }
    },
    {
        "name": "cancel_reservation",
        "description": "Cancels an existing reservation. Enforces confirmation gate (confirmed=False requests confirmation; confirmed=True cancels).",
        "parameters": {
            "type": "object",
            "properties": {
                "reservation_code": {"type": "string", "description": "The reservation code, e.g., 'RES-A05-1001'"},
                "confirmed": {"type": "boolean", "description": "Whether user explicitly confirmed the cancellation"}
            },
            "required": ["reservation_code"]
        }
    },
    {
        "name": "get_user_reservations",
        "description": "Retrieves active and historical reservations for a user.",
        "parameters": {
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "Optional user ID"},
                "status": {"type": "string", "enum": ["confirmed", "active", "completed", "cancelled"], "description": "Filter by status"}
            }
        }
    }
]


# Dispatch mapping for dynamic execution
TOOL_MAPPING = {
    "search_available_slots": search_available_slots,
    "check_slot_details": check_slot_details,
    "recommend_parking_slot": recommend_parking_slot,
    "calculate_parking_fee": calculate_parking_fee,
    "predict_parking_availability": predict_parking_availability,
    "create_reservation": create_reservation,
    "cancel_reservation": cancel_reservation,
    "get_user_reservations": get_user_reservations
}


def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes an agent tool by name with safety checks and error handling.
    """
    if tool_name not in TOOL_MAPPING:
        return {
            "success": False,
            "error": f"Unknown tool '{tool_name}'. Available tools: {list(TOOL_MAPPING.keys())}"
        }
    try:
        func = TOOL_MAPPING[tool_name]
        return func(**arguments)
    except Exception as e:
        return {
            "success": False,
            "error": f"Error executing tool '{tool_name}': {str(e)}"
        }
