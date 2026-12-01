"""
SmartPark AI - Visual Parking Map Component
Provides an interactive 2D visual layout of parking areas and slots with live status.
"""

import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.queries import get_all_areas, get_all_slots, get_slot_by_number
from agent.tools import create_reservation, calculate_parking_fee


def render_slot_tile(slot: Dict[str, Any], is_selected: bool = False):
    """
    Renders an individual parking slot tile with visual cues for status, EV, and accessibility.
    """
    slot_num = slot["slot_number"]
    status = slot["current_status"].lower()
    has_ev = bool(slot.get("has_ev_charger"))
    is_handicapped = bool(slot.get("is_handicapped"))
    
    # CSS classes based on status
    status_class_map = {
        "available": "slot-avail",
        "occupied": "slot-occ",
        "reserved": "slot-res",
        "maintenance": "slot-maint"
    }
    cls = status_class_map.get(status, "slot-maint")
    selected_border = "border: 3px solid #2563eb; transform: scale(1.05);" if is_selected else ""
    
    # Feature icons
    icons = []
    if has_ev:
        icons.append("⚡")
    if is_handicapped:
        icons.append("♿")
    icons_str = f"<div style='font-size: 0.75rem; margin-top: 2px;'>{' '.join(icons)}</div>" if icons else "<div style='height: 14px;'></div>"

    return f"""
    <div class="slot-tile {cls}" style="{selected_border}">
        <div style="font-size: 0.95rem;">{slot_num}</div>
        {icons_str}
        <div style="font-size: 0.65rem; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 2px;">
            {status}
        </div>
    </div>
    """


def render_parking_map(allow_booking: bool = True):
    """
    Renders the complete visual parking facility layout grouped by area.
    Includes filtering, interactive slot selection, and quick booking modal/form.
    """
    st.markdown("### 🗺️ Facility Interactive Layout")
    
    # Filter Controls
    col_filter1, col_filter2, col_filter3, col_filter4 = st.columns([2, 2, 1.5, 1.5])
    
    areas = get_all_areas()
    area_options = ["All Areas"] + [f"Area {a['code']} - {a['name']}" for a in areas]
    
    with col_filter1:
        selected_area_opt = st.selectbox("Filter Area", area_options, key="map_area_filter")
    with col_filter2:
        status_filter = st.selectbox(
            "Filter Status", 
            ["All Statuses", "Available", "Occupied", "Reserved", "Maintenance"],
            key="map_status_filter"
        )
    with col_filter3:
        filter_ev = st.checkbox("⚡ EV Charger", key="map_ev_filter")
    with col_filter4:
        filter_accessible = st.checkbox("♿ Accessible", key="map_acc_filter")

    # Map area code selection
    selected_area_code = None
    if selected_area_opt != "All Areas":
        selected_area_code = selected_area_opt.split(" ")[1]

    # Map status selection
    status_param = None if status_filter == "All Statuses" else status_filter.lower()

    # Query slots
    all_slots = get_all_slots(area_code=selected_area_code, status=status_param)
    
    # Apply EV and Accessible checkboxes
    if filter_ev:
        all_slots = [s for s in all_slots if s.get("has_ev_charger")]
    if filter_accessible:
        all_slots = [s for s in all_slots if s.get("is_handicapped")]

    # Legend
    st.markdown(
        """
        <div style="display: flex; gap: 15px; flex-wrap: wrap; margin: 10px 0 20px 0; font-size: 0.85rem; align-items: center; background: #f8fafc; padding: 10px 14px; border-radius: 8px; border: 1px solid #e2e8f0;">
            <span style="font-weight: 600; color: #475569;">Legend:</span>
            <span><span class="badge badge-available">🟢 Available</span></span>
            <span><span class="badge badge-occupied">🔴 Occupied</span></span>
            <span><span class="badge badge-reserved">🔵 Reserved</span></span>
            <span><span class="badge badge-maintenance">⚪ Maintenance</span></span>
            <span style="color: #64748b; margin-left: auto;">⚡ = EV Charger &nbsp;|&nbsp; ♿ = Accessible</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    if not all_slots:
        st.info("No parking slots match the selected filters. Please adjust your criteria.")
        return

    # Group slots by area
    slots_by_area = {}
    for slot in all_slots:
        ac = slot["area_code"]
        slots_by_area.setdefault(ac, []).append(slot)

    # Initialize session state for selected slot if not present
    if "selected_slot_number" not in st.session_state:
        st.session_state["selected_slot_number"] = None

    # Render each area
    for area_info in areas:
        ac = area_info["code"]
        if ac not in slots_by_area:
            continue
        
        area_slots = slots_by_area[ac]
        avail_count = sum(1 for s in area_slots if s["current_status"].lower() == "available")
        
        st.markdown(
            f"""
            <div style="margin-top: 24px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid #cbd5e1; padding-bottom: 6px;">
                <div>
                    <span style="font-size: 1.25rem; font-weight: 700; color: #1e293b;">Area {ac}: {area_info['name']}</span>
                    <span style="font-size: 0.85rem; color: #64748b; margin-left: 10px;">({area_info['description']})</span>
                </div>
                <div style="font-size: 0.85rem; color: #334155;">
                    <b>Rs. {area_info['hourly_rate']}/hr</b> &nbsp;•&nbsp; 
                    <b>{area_info['distance_meters']}m</b> from entrance &nbsp;•&nbsp; 
                    <span style="color: #166534; font-weight: 600;">{avail_count}/{len(area_slots)} Available</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Render 6 columns of slots per row
        num_cols = 6
        for row_idx in range(0, len(area_slots), num_cols):
            cols = st.columns(num_cols)
            for c_idx in range(num_cols):
                slot_idx = row_idx + c_idx
                if slot_idx < len(area_slots):
                    s = area_slots[slot_idx]
                    s_num = s["slot_number"]
                    is_selected = (st.session_state["selected_slot_number"] == s_num)
                    
                    with cols[c_idx]:
                        st.markdown(render_slot_tile(s, is_selected=is_selected), unsafe_allow_html=True)
                        if st.button(f"Inspect {s_num}", key=f"btn_inspect_{s_num}", use_container_width=True):
                            st.session_state["selected_slot_number"] = s_num
                            st.rerun()

    # Slot Inspector & Quick Booking Pane
    st.markdown("---")
    st.markdown("### 🔍 Slot Inspector & Quick Booking")
    
    selected_num = st.session_state.get("selected_slot_number")
    all_slot_numbers = [s["slot_number"] for s in all_slots]
    
    # Dropdown to allow selecting directly as well
    selected_choice = st.selectbox(
        "Select a Slot to Inspect / Book",
        options=["(Select a slot)"] + all_slot_numbers,
        index=(all_slot_numbers.index(selected_num) + 1) if selected_num in all_slot_numbers else 0,
        key="slot_inspector_dropdown"
    )
    
    if selected_choice != "(Select a slot)":
        selected_num = selected_choice
        st.session_state["selected_slot_number"] = selected_num

    if selected_num:
        slot_details = get_slot_by_number(selected_num)
        if slot_details:
            insp_col1, insp_col2 = st.columns([1.5, 1.5])
            
            with insp_col1:
                st.markdown(f"#### Details for Slot **{slot_details['slot_number']}**")
                st.markdown(f"- **Area:** Area {slot_details['area_code']} ({slot_details['area_name']})")
                st.markdown(f"- **Current Status:** {slot_details['current_status'].upper()}")
                st.markdown(f"- **Base Rate:** Rs. {slot_details['hourly_rate']} / hour")
                st.markdown(f"- **Distance to Entrance:** {slot_details['distance_meters']} meters")
                st.markdown(f"- **EV Charging Station:** {'✅ Available' if slot_details['has_ev_charger'] else '❌ No'}")
                st.markdown(f"- **Accessibility:** {'✅ Accessible (Handicapped)' if slot_details['is_handicapped'] else 'Standard'}")
                if slot_details.get("notes"):
                    st.markdown(f"- **Notes:** {slot_details['notes']}")
            
            with insp_col2:
                if slot_details["current_status"].lower() == "available" and allow_booking:
                    st.markdown("#### ⚡ Quick Reserve Slot")
                    with st.form(key=f"quick_book_form_{selected_num}"):
                        duration = st.slider("Duration (Hours)", min_value=1, max_value=8, value=2, key=f"book_dur_{selected_num}")
                        
                        fee_preview = calculate_parking_fee(selected_num, duration)
                        st.caption(f"Estimated Total: **Rs. {fee_preview['total_fee']}** ({fee_preview['explanation']})")
                        
                        confirm_submit = st.form_submit_button("Confirm Reservation Now 🚗", type="primary")
                        if confirm_submit:
                            active_user_id = st.session_state.get("current_user_id", 1)
                            res = create_reservation(
                                user_id=active_user_id,
                                slot_number=selected_num,
                                duration_hours=float(duration),
                                confirmed=True
                            )
                            if res.get("status") == "confirmed":
                                st.success(f"🎉 Slot **{selected_num}** successfully reserved! Booking Code: **{res['reservation_code']}**")
                                st.session_state["selected_slot_number"] = None
                                st.rerun()
                            else:
                                st.error(f"Reservation failed: {res.get('error', res.get('message', 'Unknown error'))}")
                elif slot_details["current_status"].lower() == "occupied":
                    st.warning(f"Slot **{selected_num}** is currently occupied by another vehicle.")
                elif slot_details["current_status"].lower() == "reserved":
                    st.info(f"Slot **{selected_num}** is currently reserved for an upcoming driver.")
                else:
                    st.error(f"Slot **{selected_num}** is currently under maintenance.")
        else:
            st.error("Slot not found.")
    else:
        st.caption("Click any slot above or select a slot from the dropdown to inspect its details and reserve it.")
