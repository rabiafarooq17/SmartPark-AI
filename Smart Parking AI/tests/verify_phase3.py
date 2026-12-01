"""
SmartPark AI - Comprehensive Phase 3 Verification Script
=============================================================================
Runs end-to-end diagnostics on:
1. Recommendation Engine (MCDA scoring & preference profiles)
2. All 8 Agent Tools
3. Safety Confirmation Protocol (Human-in-the-Loop)
4. Integration with Phase 1 SQLite & Phase 2 Scikit-learn
=============================================================================
"""

import sys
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
from recommendation.engine import recommend_best_parking_slots


def verify_phase3():
    print("=" * 70)
    print("  SmartPark AI - Comprehensive Phase 3 Verification")
    print("=" * 70)

    # 1. Recommendation Engine Checks
    print("\n[CHECK 1] Testing Multi-Criteria Recommendation Engine...")
    rec_balanced = recommend_best_parking_slots(duration_hours=2.0, preference="balanced")
    assert rec_balanced["success"], "Balanced recommendation failed"
    best_b = rec_balanced["best_slot"]
    print(f"  PASS: Balanced Recommendation : Slot {best_b['slot_number']} ({best_b['area_name']}) - Score: {best_b['final_score']}/100")

    rec_cheapest = recommend_best_parking_slots(duration_hours=2.0, preference="cheapest")
    assert rec_cheapest["best_slot"]["area_code"] == "C", "Cheapest should select Area C"
    print(f"  PASS: Cheapest Preference     : Slot {rec_cheapest['best_slot']['slot_number']} (Area C - Rs. {rec_cheapest['best_slot']['hourly_rate']}/hr)")

    rec_closest = recommend_best_parking_slots(duration_hours=2.0, preference="closest")
    assert rec_closest["best_slot"]["area_code"] == "A", "Closest should select Area A"
    print(f"  PASS: Closest Preference      : Slot {rec_closest['best_slot']['slot_number']} (Area A - {rec_closest['best_slot']['distance_meters']}m)")

    rec_budget_fail = recommend_best_parking_slots(duration_hours=2.0, max_budget=25.0)
    assert not rec_budget_fail["success"], "Should reject unrealistic budget"
    print(f"  PASS: Budget Filter Guardrail : Rejected fee above budget successfully.")

    # 2. Tool 1: search_available_slots
    print("\n[CHECK 2] Testing Tool 1: search_available_slots...")
    search_res = search_available_slots(needs_ev=True)
    assert search_res["success"] and search_res["total_found"] > 0
    print(f"  PASS: Found {search_res['total_found']} EV parking bays available.")

    # 3. Tool 2: check_slot_details
    print("\n[CHECK 3] Testing Tool 2: check_slot_details...")
    details = check_slot_details("A-01")
    assert details["success"] and details["slot_number"] == "A-01"
    print(f"  PASS: Retrieved details for A-01 (Rate: Rs. {details['hourly_rate']}/hr, EV: {details['has_ev_charger']}).")

    # 4. Tool 3: recommend_parking_slot
    print("\n[CHECK 4] Testing Tool 3: recommend_parking_slot...")
    tool_rec = recommend_parking_slot(duration_hours=3.0, preference="closest")
    assert tool_rec["success"] and "explanation" in tool_rec
    print(f"  PASS: Agent Tool Recommendation generated with natural explanation.")

    # 5. Tool 4: calculate_parking_fee
    print("\n[CHECK 5] Testing Tool 4: calculate_parking_fee...")
    fee_normal = calculate_parking_fee("A-01", duration_hours=2.0, start_hour=14)
    fee_peak = calculate_parking_fee("A-01", duration_hours=2.0, start_hour=9)
    assert fee_normal["total_fee"] == 160.0
    assert fee_peak["total_fee"] == 200.0  # 160 * 1.25 peak surge
    print(f"  PASS: Normal Fee: Rs. {fee_normal['total_fee']} | Peak Rush Fee: Rs. {fee_peak['total_fee']} (1.25x applied).")

    # 6. Tool 5: predict_parking_availability
    print("\n[CHECK 6] Testing Tool 5: predict_parking_availability (ML Integration)...")
    pred = predict_parking_availability(area_code="A", hour=9)
    assert pred["success"] and "predicted_occupancy_pct" in pred
    print(f"  PASS: ML Forecast for Area A at 9:00 AM: {pred['predicted_occupancy_pct']}% full ({pred['crowd_level']}).")

    # 7. Tool 6: create_reservation (SAFETY PROTOCOL VERIFICATION)
    print("\n[CHECK 7] Testing Tool 6: create_reservation (Safety Confirmation Gate)...")
    # Step A: unconfirmed request
    quote = create_reservation(slot_number="B-04", duration_hours=2.0, confirmed=False)
    assert quote["status"] == "pending_confirmation"
    assert quote["requires_confirmation"] is True
    print(f"  PASS: Unconfirmed booking halted safely in 'pending_confirmation' state.")

    # Step B: confirmed request
    booking = create_reservation(slot_number="B-04", duration_hours=2.0, confirmed=True)
    assert booking["status"] == "confirmed"
    res_code = booking["reservation_code"]
    print(f"  PASS: Confirmed booking created successfully! (Code: {res_code}).")

    # 8. Tool 7: cancel_reservation (SAFETY PROTOCOL VERIFICATION)
    print("\n[CHECK 8] Testing Tool 7: cancel_reservation (Safety Confirmation Gate)...")
    # Step A: unconfirmed cancel
    cancel_quote = cancel_reservation(res_code, confirmed=False)
    assert cancel_quote["status"] == "pending_confirmation"
    print(f"  PASS: Unconfirmed cancellation halted safely in 'pending_confirmation' state.")

    # Step B: confirmed cancel
    cancel_exec = cancel_reservation(res_code, confirmed=True)
    assert cancel_exec["status"] == "cancelled"
    print(f"  PASS: Confirmed cancellation executed successfully! Slot released.")

    # 9. Tool 8: get_user_reservations
    print("\n[CHECK 9] Testing Tool 8: get_user_reservations...")
    user_res = get_user_reservations()
    assert user_res["success"] and user_res["count"] >= 1
    print(f"  PASS: Retrieved {user_res['count']} booking history records.")

    # 10. Dynamic Tool Dispatcher
    print("\n[CHECK 10] Testing Tool Metadata & Dispatcher...")
    assert len(AGENT_TOOLS_METADATA) == 8
    dispatch_res = execute_tool("calculate_parking_fee", {"slot_number_or_area": "B", "duration_hours": 1.0})
    assert dispatch_res["success"]
    print(f"  PASS: Tool registry metadata validated (8 tools registered & dispatchable).")

    print("\n" + "=" * 70)
    print("  VERIFICATION RESULT: ALL 10 PHASE 3 CHECKS PASSED (100% OPERATIONAL)")
    print("=" * 70 + "\n")
    return True


if __name__ == "__main__":
    success = verify_phase3()
    sys.exit(0 if success else 1)
