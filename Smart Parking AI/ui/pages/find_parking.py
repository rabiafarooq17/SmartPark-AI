"""
SmartPark AI - Multi-Criteria Parking Recommendation Page
Allows users to enter preferences (budget, distance, EV) and ranks optimal parking spaces using MCDA.
"""

import sys
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import PEAK_HOURS
from recommendation.engine import recommend_best_parking_slots, WEIGHT_PROFILES
from agent.tools import create_reservation, calculate_parking_fee
from ui.components import render_header, render_status_badge


def render_find_parking_page():
    """Renders the interactive parking recommendation finder."""
    render_header(
        title="Intelligent Parking Finder",
        subtitle="Multi-Criteria Decision Analysis (MCDA) ranks optimal parking slots tailored to your requirements.",
        icon="🎯"
    )

    with st.sidebar:
        st.markdown("### ⚙️ Search Criteria")
        
        pref_names = {
            "balanced": "⚖️ Balanced (Best overall)",
            "cheapest": "💰 Cheapest (Lowest cost)",
            "closest": "🚶 Closest (Min walking distance)",
            "least_crowded": "🌿 Least Crowded (Quiet zone)"
        }
        
        selected_pref = st.selectbox(
            "Priority Preference",
            options=list(pref_names.keys()),
            format_func=lambda x: pref_names[x],
            index=0
        )
        
        duration = st.slider("Parking Duration (Hours)", min_value=1, max_value=12, value=2)
        
        use_budget = st.checkbox("Set Maximum Budget Limit", value=False)
        max_budget = None
        if use_budget:
            max_budget = st.number_input("Maximum Budget (Rs.)", min_value=30.0, max_value=1000.0, value=150.0, step=10.0)

        area_filter = st.selectbox(
            "Preferred Area (Optional)",
            options=["Any Area", "Area A (Ground Floor)", "Area B (Central Lot)", "Area C (Budget Outer)", "Area D (EV Covered)"],
            index=0
        )
        area_code = None if area_filter == "Any Area" else area_filter.split(" ")[1]

        col_feat1, col_feat2 = st.columns(2)
        with col_feat1:
            needs_ev = st.checkbox("⚡ EV Charger", value=False)
        with col_feat2:
            needs_accessible = st.checkbox("♿ Accessible", value=False)

        top_k = st.slider("Number of Recommendations", min_value=1, max_value=10, value=4)

    # Main content: Run Recommendation Engine
    with st.spinner("Analyzing available slots with Multi-Criteria Utility Model..."):
        rec_result = recommend_best_parking_slots(
            duration_hours=float(duration),
            preference=selected_pref,
            max_budget=max_budget,
            needs_ev=needs_ev,
            needs_handicapped=needs_accessible,
            area_code=area_code,
            limit=top_k
        )

    # Profile Description Alert
    profile_info = WEIGHT_PROFILES.get(selected_pref, {})
    st.info(
        f"**Active MCDA Profile:** `{selected_pref.title()}` — {profile_info.get('description', '')} "
        f"(Weights: Price={profile_info.get('price')}, Distance={profile_info.get('distance')}, "
        f"Crowd={profile_info.get('availability')}, Features={profile_info.get('feature')})"
    )

    if not rec_result.get("success") or not rec_result.get("ranked_slots"):
        st.warning(
            rec_result.get("message", "No parking slots currently match your specific filters.")
        )
        return

    ranked_slots = rec_result.get("ranked_slots", [])
    st.markdown(f"### Found {len(ranked_slots)} Ranked Options")

    # Overall explanation
    if rec_result.get("explanation"):
        st.markdown(
            f"""
            <div style="background: #f0fdf4; border: 1px solid #bbf7d0; padding: 12px 16px; border-radius: 8px; margin-bottom: 16px; font-size: 0.92rem; color: #166534;">
                🤖 <b>Agent Recommendation Insight:</b> {rec_result['explanation']}
            </div>
            """,
            unsafe_allow_html=True
        )

    # Render recommendation cards
    from datetime import datetime
    curr_hr = datetime.now().hour
    is_peak_now = any(s <= curr_hr <= e for s, e in PEAK_HOURS)
    for idx, slot in enumerate(ranked_slots, start=1):
        score = slot.get("final_score", 0.0)
        breakdown = slot.get("score_breakdown", {})
        total_fee = slot.get("total_fee", 0.0)
        is_peak = is_peak_now
        
        badge_color = "#10b981" if idx == 1 else "#3b82f6"
        top_pick_label = "🏆 TOP PICK" if idx == 1 else f"Option #{idx}"
        
        with st.container():
            st.markdown(
                f"""
                <div class="rec-card" style="border-left-color: {badge_color};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <div>
                            <span style="background-color: {badge_color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: 700; margin-right: 8px;">
                                {top_pick_label}
                            </span>
                            <span style="font-size: 1.3rem; font-weight: 700; color: #0f172a;">Slot {slot['slot_number']}</span>
                            <span style="font-size: 0.95rem; color: #64748b; margin-left: 8px;">Area {slot['area_code']}: {slot['area_name']}</span>
                        </div>
                        <div style="text-align: right;">
                            <span style="font-size: 1.4rem; font-weight: 800; color: #2563eb;">{score:.1f}</span>
                            <span style="font-size: 0.8rem; color: #64748b;"> / 100 pts</span>
                        </div>
                    </div>
                    <div style="display: flex; gap: 20px; font-size: 0.88rem; color: #334155; margin-bottom: 10px; flex-wrap: wrap;">
                        <span>💰 Rate: <b>Rs. {slot['hourly_rate']}/hr</b></span>
                        <span>🚶 Distance: <b>{slot['distance_meters']}m</b></span>
                        <span>⚡ EV Charger: <b>{'Yes' if slot.get('has_ev_charger') else 'No'}</b></span>
                        <span>♿ Accessible: <b>{'Yes' if slot.get('is_handicapped') else 'No'}</b></span>
                        <span>🏷️ Total Est. ({duration} hrs): <b>Rs. {total_fee:.2f}</b></span>
                    </div>
                    <div style="font-size: 0.78rem; color: #64748b; background: #f8fafc; padding: 6px 10px; border-radius: 4px;">
                        MCDA Sub-Scores: Price: {breakdown.get('price_score', 0)} | Distance: {breakdown.get('distance_score', 0)} | Availability: {breakdown.get('availability_score', 0)} | Features: {breakdown.get('feature_score', 0)}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Booking expansion inside card
            with st.expander(f"Book Slot {slot['slot_number']} Now", expanded=False):
                with st.form(key=f"book_rec_form_{slot['slot_number']}"):
                    st.caption(
                        f"Reservation duration: **{duration} hours** | "
                        f"Calculated Total: **Rs. {total_fee:.2f}** "
                        f"({'Peak Multiplier Applied' if is_peak else 'Standard Rate'})"
                    )
                    
                    submit_book = st.form_submit_button(f"Confirm Booking for {slot['slot_number']} 🚗", type="primary")
                    if submit_book:
                        active_user_id = st.session_state.get("current_user_id", 1)
                        res = create_reservation(
                            user_id=active_user_id,
                            slot_number=slot["slot_number"],
                            duration_hours=float(duration),
                            confirmed=True
                        )
                        if res.get("status") == "confirmed":
                            st.success(f"🎉 Booking Confirmed! Reservation Code: **{res['reservation_code']}**")
                            st.rerun()
                        else:
                            st.error(f"Booking could not be confirmed: {res.get('error', res.get('message', 'Slot unavailable'))}")
