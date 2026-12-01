"""
SmartPark AI - Main Application Entry Point
Streamlit Web Application & Navigation Controller for BS Computer Science AI Project.
"""

import sys
from pathlib import Path
import streamlit as st

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ui.styles import CUSTOM_CSS
from ui.pages.dashboard import render_dashboard_page
from ui.pages.assistant import render_assistant_page
from ui.pages.find_parking import render_find_parking_page
from ui.pages.parking_map_view import render_parking_map_page
from ui.pages.reservations_view import render_reservations_page
from ui.pages.prediction_view import render_prediction_page
from ui.pages.admin_view import render_admin_page
from ui.pages.about_view import render_about_page
from database.connection import get_db_cursor


# Set modern page configuration
st.set_page_config(
    page_title="SmartPark AI – Intelligent Parking Agent",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject custom styling
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def get_demo_users():
    """Fetches seeded demo users for the sidebar profile selector."""
    try:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT id, full_name, phone FROM users ORDER BY id ASC;")
            return [dict(row) for row in cursor.fetchall()]
    except Exception:
        return [{"id": 1, "full_name": "Ahmed Khan", "phone": "0300-1234567"}]


def main():
    """Main routing and sidebar controller."""
    # Sidebar Navigation & Branding
    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 10px 0 16px 0; border-bottom: 1px solid #e2e8f0; margin-bottom: 16px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span style="font-size: 2.2rem;">🚗</span>
                    <div>
                        <div style="font-size: 1.3rem; font-weight: 800; color: #0f172a; line-height: 1.1;">SmartPark AI</div>
                        <div style="font-size: 0.78rem; font-weight: 600; color: #2563eb; text-transform: uppercase; letter-spacing: 0.05em;">Intelligent Agent</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Active User Switcher
        users = get_demo_users()
        user_map = {f"{u['full_name']} ({u['phone'] or 'Staff'})": u['id'] for u in users}
        selected_user_label = st.selectbox(
            "👤 Active User Profile",
            options=list(user_map.keys()),
            index=0,
            help="Switch active driver account for reservations and chat history."
        )
        st.session_state["current_user_id"] = user_map[selected_user_label]

        st.markdown("---")
        st.markdown("**🧭 Navigation Menu**")

        nav_options = [
            "📊 Facility Dashboard",
            "🤖 AI Assistant Chat",
            "🎯 Find Parking & Recommendations",
            "🗺️ Visual Parking Map",
            "🎫 My Reservations",
            "🧠 ML Occupancy Predictions",
            "🛡️ Admin & Audit Panel",
            "🎓 About & Viva Guide"
        ]

        # Use session state to support navigation links if set
        if "current_page" not in st.session_state:
            st.session_state["current_page"] = nav_options[0]

        current_idx = nav_options.index(st.session_state["current_page"]) if st.session_state["current_page"] in nav_options else 0
        selected_page = st.radio("Select View", nav_options, index=current_idx, label_visibility="collapsed")
        st.session_state["current_page"] = selected_page

        st.markdown("---")
        st.markdown(
            """
            <div style="font-size: 0.75rem; color: #94a3b8; line-height: 1.4;">
                <b>Project:</b> SmartPark AI<br>
                <b>Course:</b> Artificial Intelligence (BS CS)<br>
                <b>Status:</b> 🟢 System Online
            </div>
            """,
            unsafe_allow_html=True
        )

    # Route to Selected Page
    if "Facility Dashboard" in selected_page:
        render_dashboard_page()
    elif "AI Assistant Chat" in selected_page:
        render_assistant_page()
    elif "Find Parking" in selected_page:
        render_find_parking_page()
    elif "Visual Parking Map" in selected_page:
        render_parking_map_page()
    elif "My Reservations" in selected_page:
        render_reservations_page()
    elif "ML Occupancy Predictions" in selected_page:
        render_prediction_page()
    elif "Admin & Audit Panel" in selected_page:
        render_admin_page()
    elif "About & Viva Guide" in selected_page:
        render_about_page()
    else:
        render_dashboard_page()


if __name__ == "__main__":
    main()
