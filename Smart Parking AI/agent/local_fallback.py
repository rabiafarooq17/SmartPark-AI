"""
SmartPark AI - Local Intelligent Fallback Agent
=============================================================================
Provides 100% offline, zero-cost symbolic NLP and intent parsing.
Enables full university viva demonstrations without internet or API keys.

Maps natural language requests directly to the 8 existing Agent Tools:
- search_available_slots()
- check_slot_details()
- recommend_parking_slot()
- calculate_parking_fee()
- predict_parking_availability()
- create_reservation()
- cancel_reservation()
- get_user_reservations()

SAFETY GUARANTEE:
Enforces Human-in-the-Loop confirmation state machine before modifying
any database record.
=============================================================================
"""

import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.tools import (
    calculate_parking_fee,
    cancel_reservation,
    check_slot_details,
    create_reservation,
    get_user_reservations,
    predict_parking_availability,
    recommend_parking_slot,
    search_available_slots
)


def extract_duration(text: str) -> float:
    """Extracts requested parking duration in hours from text (defaults to 2.0)."""
    # Matches: 'for 3 hours', '3.5h', '3 hrs', 'staying for 2 hours'
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h\b)", text, re.IGNORECASE)
    if match:
        try:
            return max(0.5, float(match.group(1)))
        except ValueError:
            pass
    return 2.0


def extract_budget(text: str) -> Optional[float]:
    """Extracts budget constraint from user request (e.g. 'under 200', 'budget of Rs. 150')."""
    # Matches: 'under Rs. 200', 'budget 150', 'below 100', 'under 200'
    patterns = [
        r"(?:under|below|less than|max(?:imum)? budget of?|within)\s*(?:rs\.?|pkr)?\s*(\d+(?:\.\d+)?)",
        r"(?:budget|price)\s*(?:of|is|under)?\s*(?:rs\.?|pkr)?\s*(\d+(?:\.\d+)?)"
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                pass
    return None


def extract_area_code(text: str) -> Optional[str]:
    """Extracts parking area code ('A', 'B', 'C', 'D') from text."""
    match = re.search(r"\barea\s*([a-d])\b", text, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    return None


def extract_slot_number(text: str) -> Optional[str]:
    """Extracts slot number like 'A-01', 'B-04', 'c-12' from text."""
    match = re.search(r"\b([a-d])-?(\d{1,2})\b", text, re.IGNORECASE)
    if match:
        area = match.group(1).upper()
        num = int(match.group(2))
        return f"{area}-{num:02d}"
    return None


def extract_reservation_code(text: str) -> Optional[str]:
    """Extracts reservation code like 'RES-A01-1234' from text."""
    match = re.search(r"\b(RES-[A-Z0-9]+-[0-9]+)\b", text, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    return None


def extract_hour(text: str) -> Optional[int]:
    """Extracts target time hour from text (e.g. 'at 5 PM', 'at 9:00', 'at 17:00')."""
    match_12h = re.search(r"\bat\s*(\d{1,2})(?::\d{2})?\s*(am|pm)\b", text, re.IGNORECASE)
    if match_12h:
        hr = int(match_12h.group(1))
        period = match_12h.group(2).lower()
        if period == "pm" and hr < 12:
            hr += 12
        elif period == "am" and hr == 12:
            hr = 0
        return max(0, min(23, hr))

    match_24h = re.search(r"\bat\s*(\d{1,2})(?::00)?\b", text, re.IGNORECASE)
    if match_24h:
        hr = int(match_24h.group(1))
        if 0 <= hr <= 23:
            return hr

    return None


class LocalFallbackAgent:
    """
    Symbolic Natural Language Understanding and Intent Resolution Engine.
    Executes existing Python agent tools directly based on parsed intent.
    """

    def process_turn(
        self,
        user_prompt: str,
        user_id: int = 1,
        pending_action: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Parses user prompt, determines intent, executes tool, and returns response.
        
        Returns dict:
        {
            "intent": str,
            "response": str,
            "tools_called": list[str],
            "tool_results": any,
            "pending_action": optional dict (if confirmation needed),
            "booking_status": str,
            "reasoning_summary": str
        }
        """
        prompt_lower = user_prompt.lower().strip()

        # -------------------------------------------------------------
        # 1. Check for Pending Confirmation Response ("yes" / "no")
        # -------------------------------------------------------------
        if pending_action:
            is_affirmative = bool(re.search(r"\b(yes|confirm|proceed|ok|sure|yeah|yep|do it)\b", prompt_lower))
            is_negative = bool(re.search(r"\b(no|cancel|stop|abort|don't|dont|nevermind)\b", prompt_lower))

            if is_affirmative:
                action_type = pending_action.get("action")
                if action_type == "create_reservation":
                    # Execute confirmed booking!
                    booking_res = create_reservation(
                        user_id=user_id,
                        slot_number=pending_action["slot_number"],
                        start_time=pending_action.get("start_time"),
                        duration_hours=pending_action.get("duration_hours", 2.0),
                        confirmed=True
                    )
                    return {
                        "intent": "confirm_booking",
                        "response": (
                            f"Booking Confirmed! Slot {booking_res['slot_number']} is reserved for you. "
                            f"Your booking reference is {booking_res['reservation_code']}. "
                            f"Valid from {booking_res['start_time']} to {booking_res['end_time']}. "
                            f"Total Fee: Rs. {booking_res['total_fee']:.2f}."
                        ),
                        "tools_called": ["create_reservation"],
                        "tool_results": booking_res,
                        "pending_action": None,
                        "booking_status": "confirmed",
                        "reasoning_summary": f"User confirmed reservation for slot {booking_res['slot_number']}."
                    }

                elif action_type == "cancel_reservation":
                    # Execute confirmed cancellation!
                    cancel_res = cancel_reservation(
                        reservation_code=pending_action["reservation_code"],
                        user_id=user_id,
                        confirmed=True
                    )
                    return {
                        "intent": "confirm_cancellation",
                        "response": cancel_res["message"],
                        "tools_called": ["cancel_reservation"],
                        "tool_results": cancel_res,
                        "pending_action": None,
                        "booking_status": "cancelled",
                        "reasoning_summary": f"User confirmed cancellation for {pending_action['reservation_code']}."
                    }

            elif is_negative:
                return {
                    "intent": "cancel_pending_action",
                    "response": "Understood. The action has been cancelled and no changes were made to the database.",
                    "tools_called": [],
                    "tool_results": None,
                    "pending_action": None,
                    "booking_status": "rejected",
                    "reasoning_summary": "User rejected pending confirmation."
                }

        # -------------------------------------------------------------
        # 2. Extract Common Entities
        # -------------------------------------------------------------
        duration = extract_duration(prompt_lower)
        budget = extract_budget(prompt_lower)
        area_code = extract_area_code(prompt_lower)
        slot_number = extract_slot_number(prompt_lower)
        res_code = extract_reservation_code(user_prompt)
        target_hour = extract_hour(prompt_lower)

        needs_ev = bool(re.search(r"\b(ev|electric|charging|charger)\b", prompt_lower))
        needs_handicapped = bool(re.search(r"\b(handicapped|disabled|wheelchair|accessible)\b", prompt_lower))

        # -------------------------------------------------------------
        # 3. Intent: Direct Slot Booking Request
        # -------------------------------------------------------------
        if any(w in prompt_lower for w in ["book", "reserve"]) and slot_number:
            quote = create_reservation(
                user_id=user_id,
                slot_number=slot_number,
                duration_hours=duration,
                confirmed=False  # Always false initially for safety confirmation!
            )
            if not quote.get("success"):
                return {
                    "intent": "create_reservation",
                    "response": f"Cannot book slot {slot_number}: {quote.get('error')}",
                    "tools_called": ["create_reservation"],
                    "tool_results": quote,
                    "pending_action": None,
                    "booking_status": "rejected",
                    "reasoning_summary": f"Booking request rejected: {quote.get('error')}"
                }

            return {
                "intent": "create_reservation",
                "response": quote["confirmation_prompt"],
                "tools_called": ["create_reservation"],
                "tool_results": quote,
                "pending_action": quote,  # Stored for next turn
                "booking_status": "pending_confirmation",
                "reasoning_summary": f"Initiated reservation quote for {slot_number}. Awaiting confirmation."
            }

        # -------------------------------------------------------------
        # 4. Intent: Cancellation Request
        # -------------------------------------------------------------
        if "cancel" in prompt_lower:
            # Check if code given directly, or find user's latest booking
            if not res_code:
                user_bookings = get_user_reservations(user_id=user_id, status="confirmed")
                if user_bookings["reservations"]:
                    res_code = user_bookings["reservations"][0]["reservation_code"]

            if res_code:
                cancel_quote = cancel_reservation(reservation_code=res_code, user_id=user_id, confirmed=False)
                if not cancel_quote.get("success"):
                    return {
                        "intent": "cancel_reservation",
                        "response": cancel_quote.get("error", "Failed to find reservation."),
                        "tools_called": ["cancel_reservation"],
                        "tool_results": cancel_quote,
                        "pending_action": None,
                        "booking_status": "rejected",
                        "reasoning_summary": f"Cancellation rejected: {cancel_quote.get('error')}"
                    }

                return {
                    "intent": "cancel_reservation",
                    "response": cancel_quote["confirmation_prompt"],
                    "tools_called": ["cancel_reservation"],
                    "tool_results": cancel_quote,
                    "pending_action": cancel_quote,
                    "booking_status": "pending_confirmation",
                    "reasoning_summary": f"Prompting user confirmation to cancel {res_code}."
                }
            else:
                return {
                    "intent": "cancel_reservation",
                    "response": "Please specify the reservation code you wish to cancel (e.g. 'Cancel RES-A05-1001') or say 'Show my reservations'.",
                    "tools_called": ["get_user_reservations"],
                    "tool_results": None,
                    "pending_action": None,
                    "booking_status": "info_only",
                    "reasoning_summary": "User requested cancellation but no reservation code was specified."
                }

        # -------------------------------------------------------------
        # 5. Intent: View User Reservations
        # -------------------------------------------------------------
        if any(p in prompt_lower for p in ["my reservation", "my booking", "show reservations", "view bookings", "list reservations"]):
            bookings = get_user_reservations(user_id=user_id)
            records = bookings["reservations"]
            if not records:
                msg = "You currently have no active or previous parking reservations."
            else:
                lines = [f"You have {len(records)} reservation(s):"]
                for b in records[:5]:
                    lines.append(
                        f"- Ref: **{b['reservation_code']}** | Slot: **{b['slot_number']}** ({b['area_name']}) | "
                        f"Fee: Rs. {b['total_fee']} | Status: `{b['status']}`"
                    )
                msg = "\n".join(lines)

            return {
                "intent": "get_user_reservations",
                "response": msg,
                "tools_called": ["get_user_reservations"],
                "tool_results": bookings,
                "pending_action": None,
                "booking_status": "info_only",
                "reasoning_summary": f"Retrieved {len(records)} reservations for user."
            }

        # -------------------------------------------------------------
        # 6. Intent: Check Slot Details (e.g. "is A-01 available?", "details for B-03")
        # -------------------------------------------------------------
        if slot_number and any(w in prompt_lower for w in ["check", "status", "detail", "info", "is"]):
            details = check_slot_details(slot_number)
            if not details["success"]:
                msg = details["error"]
            else:
                msg = (
                    f"**Slot {details['slot_number']} Details:**\n"
                    f"- Area: {details['area_name']}\n"
                    f"- Status: **{details['current_status'].upper()}** ({details['status_explanation']})\n"
                    f"- Rate: Rs. {details['hourly_rate']}/hr\n"
                    f"- Distance to Entrance: {details['distance_meters']} meters\n"
                    f"- EV Charger: {'Yes' if details['has_ev_charger'] else 'No'}\n"
                    f"- Accessible: {'Yes' if details['is_handicapped'] else 'No'}"
                )
            return {
                "intent": "check_slot_details",
                "response": msg,
                "tools_called": ["check_slot_details"],
                "tool_results": details,
                "pending_action": None,
                "booking_status": "info_only",
                "reasoning_summary": f"Checked details for slot {slot_number}."
            }

        # -------------------------------------------------------------
        # 7. Intent: Parking Availability Prediction (Phase 2 ML)
        # -------------------------------------------------------------
        if any(w in prompt_lower for w in ["crowded", "occupancy", "traffic", "busy", "predict", "forecast"]) or (
            "available" in prompt_lower and target_hour is not None
        ):
            pred_area = area_code or "A"
            pred_hour = target_hour if target_hour is not None else datetime.now().hour
            pred = predict_parking_availability(area_code=pred_area, hour=pred_hour)

            return {
                "intent": "predict_parking_availability",
                "response": pred["explanation"],
                "tools_called": ["predict_parking_availability"],
                "tool_results": pred,
                "pending_action": None,
                "booking_status": "info_only",
                "reasoning_summary": f"Forecasted parking traffic for Area {pred_area} at {pred_hour}:00."
            }

        # -------------------------------------------------------------
        # 8. Intent: Fee Calculation
        # -------------------------------------------------------------
        if any(w in prompt_lower for w in ["fee", "cost", "how much", "rate", "price"]) and not any(w in prompt_lower for w in ["find", "cheapest", "recommend"]):
            calc_target = slot_number or area_code or "B"
            fee_info = calculate_parking_fee(slot_number_or_area=calc_target, duration_hours=duration)

            return {
                "intent": "calculate_parking_fee",
                "response": fee_info["explanation"],
                "tools_called": ["calculate_parking_fee"],
                "tool_results": fee_info,
                "pending_action": None,
                "booking_status": "info_only",
                "reasoning_summary": f"Calculated parking fee for {calc_target} ({duration} hours)."
            }

        # -------------------------------------------------------------
        # 9. Intent: Recommend Parking Space (Multi-Criteria Decision Analysis)
        # -------------------------------------------------------------
        preference = "balanced"
        if any(w in prompt_lower for w in ["cheapest", "cheap", "lowest cost", "low price", "affordable", "economy"]):
            preference = "cheapest"
        elif any(w in prompt_lower for w in ["closest", "near entrance", "near gate", "shortest walk", "entrance"]):
            preference = "closest"
        elif any(w in prompt_lower for w in ["less crowded", "least crowded", "empty", "quiet"]):
            preference = "least_crowded"

        rec = recommend_parking_slot(
            duration_hours=duration,
            preference=preference,
            max_budget=budget,
            needs_ev=needs_ev,
            needs_handicapped=needs_handicapped,
            area_code=area_code
        )

        if not rec["success"]:
            msg = rec.get("message", "No suitable parking slots found matching your criteria.")
        else:
            best = rec["best_slot"]
            breakdown = best["score_breakdown"]
            msg = (
                f"{rec['explanation']}\n\n"
                f"**Slot Summary:**\n"
                f"- Slot: **{best['slot_number']}** ({best['area_name']})\n"
                f"- Rate: Rs. {best['hourly_rate']}/hr (Total: Rs. {best['total_fee']} for {duration}h)\n"
                f"- Distance: {best['distance_meters']}m from entrance\n"
                f"- Score: **{best['final_score']}/100** (Price: {breakdown['price_score']}, Distance: {breakdown['distance_score']}, Availability: {breakdown['availability_score']})\n\n"
                f"Would you like to reserve **{best['slot_number']}**? (Say *'Book {best['slot_number']}'* to proceed)"
            )

        return {
            "intent": "recommend_parking_slot",
            "response": msg,
            "tools_called": ["recommend_parking_slot"],
            "tool_results": rec,
            "pending_action": None,
            "booking_status": "info_only",
            "reasoning_summary": f"Recommended best parking slot using '{preference}' preference profile."
        }
