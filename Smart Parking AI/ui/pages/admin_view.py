"""
SmartPark AI - Administration & System Audit Panel
Provides authenticated slot status overrides, agent activity audit trail, and system maintenance.
"""

import os
import sys
import json
from pathlib import Path
import streamlit as st
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.queries import (
    get_all_slots, 
    update_slot_status, 
    get_recent_activity_logs, 
    get_all_areas,
    get_user_reservations as get_all_reservations
)
from config import ADMIN_PASSWORD
from database.init_db import initialize_database
from ui.components import render_header, render_status_badge


def render_admin_page():
    """Renders the administrative dashboard with password protection."""
    render_header(
        title="SmartPark AI Administration Panel",
        subtitle="Manage parking bay states, inspect agent reasoning audit trails, and control facility configurations.",
        icon="🛡️"
    )

    admin_secret = ADMIN_PASSWORD

    # Session authentication check
    if "admin_authenticated" not in st.session_state:
        st.session_state["admin_authenticated"] = False

    if not st.session_state["admin_authenticated"]:
        st.markdown("### 🔒 Administrator Login Required")
        with st.form("admin_login_form"):
            entered_password = st.text_input("Enter Admin Password", type="password", help="Configured via ADMIN_PASSWORD environment variable in .env")
            submitted = st.form_submit_button("Authenticate 🔑")
            if submitted:
                if entered_password == admin_secret:
                    st.session_state["admin_authenticated"] = True
                    st.success("Authentication successful! Loading management tools...")
                    st.rerun()
                else:
                    st.error("Invalid administrator password. Please try again.")
        return

    # Authenticated View
    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        st.success("🟢 Authenticated as **System Administrator**")
    with top_col2:
        if st.button("🚪 Logout Admin", use_container_width=True):
            st.session_state["admin_authenticated"] = False
            st.rerun()

    tab_slots, tab_audit, tab_res, tab_sys = st.tabs([
        "🔧 Slot Status Manager",
        "🕵️ Agent Audit Trail",
        "📑 All Reservations",
        "⚙️ Database & System Tools"
    ])

    # Tab 1: Slot Status Manager
    with tab_slots:
        st.markdown("### 🎛️ Manual Slot Status Control")
        st.caption("Override physical bay states (e.g. close slot for maintenance, manually mark occupied).")

        all_slots = get_all_slots()
        slot_numbers = [s["slot_number"] for s in all_slots]

        ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([1.5, 1.5, 1])
        
        with ctrl_col1:
            target_slot = st.selectbox("Select Parking Slot", options=slot_numbers, key="admin_slot_select")
        
        # Get current slot info
        curr_slot = next((s for s in all_slots if s["slot_number"] == target_slot), None)
        curr_status = curr_slot["current_status"] if curr_slot else "unknown"

        with ctrl_col2:
            status_options = ["available", "occupied", "reserved", "maintenance"]
            idx = status_options.index(curr_status) if curr_status in status_options else 0
            new_status = st.selectbox("New Target Status", options=status_options, index=idx, key="admin_status_select")

        with ctrl_col3:
            st.write("")
            st.write("")
            if st.button("Apply Status Change 💾", type="primary", use_container_width=True):
                success = update_slot_status(target_slot, new_status)
                if success:
                    st.success(f"Slot **{target_slot}** status updated to `{new_status.upper()}`!")
                    st.rerun()
                else:
                    st.error(f"Failed to update slot {target_slot}.")

        if curr_slot:
            st.markdown(
                f"""
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 16px; margin-top: 10px; font-size: 0.9rem;">
                    Slot: <b>{curr_slot['slot_number']}</b> | 
                    Area: <b>{curr_slot['area_code']} ({curr_slot['area_name']})</b> | 
                    Current State: {render_status_badge(curr_status)} | 
                    Rate: <b>Rs. {curr_slot['hourly_rate']}/hr</b> | 
                    EV Charger: <b>{'Yes' if curr_slot['has_ev_charger'] else 'No'}</b>
                </div>
                """,
                unsafe_allow_html=True
            )

    # Tab 2: Agent Audit Trail
    with tab_audit:
        st.markdown("### 📜 AI Agent Decision & Activity Log")
        st.caption("Live SQLite audit trail records every user interaction, detected intent, tool execution, and reasoning.")

        logs = get_recent_activity_logs(limit=50)
        
        if not logs:
            st.info("No agent activity has been logged yet.")
        else:
            filter_text = st.text_input("Filter Logs by Keyword (Intent, Prompt, or Recommendation)", key="admin_log_filter")
            
            filtered_logs = logs
            if filter_text:
                ft = filter_text.lower()
                filtered_logs = [
                    l for l in logs 
                    if ft in str(l.get("intent_detected", "")).lower() 
                    or ft in str(l.get("user_prompt", "")).lower()
                    or ft in str(l.get("recommendation_given", "")).lower()
                ]

            st.write(f"Showing **{len(filtered_logs)}** logged events:")

            for log in filtered_logs:
                with st.expander(f"🕒 {log['timestamp']} — Intent: `{log.get('intent_detected', 'Unknown')}` (Mode: {log.get('agent_mode', 'N/A')})"):
                    st.markdown(f"**User Prompt:** *\"{log.get('user_prompt', '')}\"*")
                    st.markdown(f"**Agent Mode:** `{log.get('agent_mode', '')}` | **Booking Status:** `{log.get('booking_status', '')}`")
                    st.markdown(f"**Tools Called:** `{log.get('tools_called', '[]')}`")
                    st.markdown(f"**AI Reasoning:** {log.get('reasoning_summary', 'N/A')}")
                    st.markdown(f"**Agent Response / Recommendation:**")
                    st.info(log.get("recommendation_given", "No response text logged."))

    # Tab 3: All Reservations
    with tab_res:
        st.markdown("### 📑 System-Wide Reservations Master Table")
        all_bookings = get_all_reservations()
        if all_bookings:
            df_all = pd.DataFrame([
                {
                    "ID": b["id"],
                    "Code": b["reservation_code"],
                    "Slot": b["slot_number"],
                    "Area": b.get("area_name", "N/A"),
                    "User": b.get("full_name") or b.get("username", "Driver"),
                    "Start Time": b["start_time"],
                    "End Time": b["end_time"],
                    "Fee (Rs.)": f"Rs. {b['total_fee']:.2f}",
                    "Status": b["status"].upper()
                }
                for b in all_bookings
            ])
            st.dataframe(df_all, use_container_width=True, hide_index=True)
        else:
            st.info("No reservations recorded in the database.")

    # Tab 4: System Tools & DB Reset
    with tab_sys:
        st.markdown("### ⚠️ Database Maintenance & Reseed")
        st.warning("Resetting the database will drop all dynamic reservations and restore clean initial demo seeds.")
        
        confirm_reset = st.checkbox("I understand that this will erase current test bookings and reseed default data.", key="chk_confirm_reset")
        if st.button("Reset & Reseed Database Now 🔄", type="secondary", disabled=not confirm_reset):
            try:
                initialize_database(force=True)
                st.success("Database successfully re-initialized and reseeded with clean demo data!")
                st.rerun()
            except Exception as e:
                st.error(f"Error resetting database: {str(e)}")
