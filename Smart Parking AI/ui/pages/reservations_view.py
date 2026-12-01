"""
SmartPark AI - Reservations Management Page
Enables drivers and staff to view active bookings, track status, and cancel reservations safely.
"""

import sys
from pathlib import Path
import streamlit as st
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.tools import get_user_reservations, cancel_reservation
from database.connection import get_db_cursor
from ui.components import render_header, render_status_badge


def get_all_users_list():
    """Fetches list of registered users for quick profile switching."""
    with get_db_cursor() as cursor:
        cursor.execute("SELECT id, full_name, phone, email FROM users ORDER BY id ASC;")
        return [dict(row) for row in cursor.fetchall()]


def render_reservations_page():
    """Renders the reservations management view."""
    render_header(
        title="My Parking Reservations",
        subtitle="View and manage your active and past parking reservations with instant status updates.",
        icon="🎫"
    )

    users = get_all_users_list()
    user_options = {f"{u['full_name']} ({u['phone'] or 'Staff'})": u['id'] for u in users}
    user_options["All System Bookings"] = None

    col_filter1, col_filter2, col_filter3 = st.columns([2, 1.5, 1])
    
    with col_filter1:
        selected_user_str = st.selectbox("Select Driver / Account", list(user_options.keys()), index=0)
        selected_user_id = user_options[selected_user_str]
    
    with col_filter2:
        status_filter = st.selectbox("Filter Status", ["All", "confirmed", "active", "completed", "cancelled"], index=0)
        status_param = None if status_filter == "All" else status_filter.lower()

    with col_filter3:
        st.write("")
        st.write("")
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    # Query reservations
    res_data = get_user_reservations(user_id=selected_user_id, status=status_param)
    reservations = res_data.get("reservations", [])

    if not reservations:
        st.info("No reservations found matching your criteria.")
        return

    # Count breakdown
    active_count = sum(1 for r in reservations if r["status"].lower() in ("active", "confirmed"))
    completed_count = sum(1 for r in reservations if r["status"].lower() == "completed")
    cancelled_count = sum(1 for r in reservations if r["status"].lower() == "cancelled")

    st.markdown(
        f"""
        <div style="display: flex; gap: 20px; margin-bottom: 20px; font-size: 0.9rem; color: #475569;">
            <span>Total Bookings: <b>{len(reservations)}</b></span>
            <span>Active / Confirmed: <b style="color: #15803d;">{active_count}</b></span>
            <span>Completed: <b style="color: #64748b;">{completed_count}</b></span>
            <span>Cancelled: <b style="color: #b91c1c;">{cancelled_count}</b></span>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Active / Confirmed Reservations Section
    active_res = [r for r in reservations if r["status"].lower() in ("active", "confirmed")]
    if active_res:
        st.markdown("### 🟢 Active & Confirmed Reservations")
        for r in active_res:
            code = r["reservation_code"]
            slot = r["slot_number"]
            area = r.get("area_name", "N/A")
            start = r["start_time"]
            end = r["end_time"]
            fee = r["total_fee"]
            user_name = r.get("full_name") or r.get("username") or "Driver"
            
            with st.container():
                st.markdown(
                    f"""
                    <div style="background: #ffffff; border: 1px solid #bbf7d0; border-left: 5px solid #16a34a; border-radius: 8px; padding: 16px; margin-bottom: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <span style="font-size: 1.25rem; font-weight: 700; color: #0f172a;">Slot {slot}</span>
                                <span style="font-size: 0.9rem; color: #475569; margin-left: 8px;">({area})</span>
                                <span style="margin-left: 10px;">{render_status_badge('active')}</span>
                            </div>
                            <div style="font-size: 1.15rem; font-weight: 700; color: #166534;">
                                Rs. {fee:.2f}
                            </div>
                        </div>
                        <div style="display: flex; gap: 24px; font-size: 0.85rem; color: #475569; margin-top: 8px; flex-wrap: wrap;">
                            <span>🏷️ Booking Code: <b>{code}</b></span>
                            <span>👤 Driver: <b>{user_name}</b></span>
                            <span>🕒 From: <b>{start}</b></span>
                            <span>🏁 Until: <b>{end}</b></span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # Cancellation expansion
                with st.expander(f"⚠️ Cancel Reservation {code}", expanded=False):
                    st.warning(f"Are you sure you want to cancel reservation **{code}** for Slot **{slot}**? The slot will immediately be made available for other drivers.")
                    if st.button(f"Yes, Cancel {code} Now", key=f"cancel_btn_{code}", type="primary"):
                        cancel_res = cancel_reservation(code, confirmed=True)
                        if cancel_res["status"] == "cancelled":
                            st.success(f"Reservation **{code}** has been cancelled successfully!")
                            st.rerun()
                        else:
                            st.error(f"Failed to cancel: {cancel_res.get('error', 'Unknown error')}")

    # Past & Cancelled History
    history_res = [r for r in reservations if r["status"].lower() not in ("active", "confirmed")]
    if history_res:
        st.markdown("### 📜 Past / Cancelled Bookings History")
        df_hist = pd.DataFrame([
            {
                "Code": r["reservation_code"],
                "Slot": r["slot_number"],
                "Area": r.get("area_name", "N/A"),
                "Driver": r.get("full_name") or r.get("username") or "Driver",
                "Start Time": r["start_time"],
                "End Time": r["end_time"],
                "Fee (Rs.)": f"Rs. {r['total_fee']:.2f}",
                "Status": r["status"].upper()
            }
            for r in history_res
        ])
        st.dataframe(df_hist, use_container_width=True, hide_index=True)
