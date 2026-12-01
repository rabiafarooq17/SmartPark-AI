"""
SmartPark AI - Analytics & Facility Dashboard Page
Provides high-level KPIs, real-time slot occupancy breakdowns, and Plotly visual charts.
"""

import sys
from datetime import datetime
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.queries import get_dashboard_summary, get_all_areas, get_all_slots
from config import PEAK_HOUR_MULTIPLIER, PEAK_HOURS
from ui.components import render_header, render_metric_card


def _is_peak_hour(hour: int) -> bool:
    """Checks if the given hour falls within any configured peak traffic window."""
    return any(start <= hour <= end for start, end in PEAK_HOURS)


def render_dashboard_page():
    """Renders the main KPI and visual analytics dashboard."""
    render_header(
        title="SmartPark AI Command Center",
        subtitle="Real-time facility utilization, area statistics, and intelligent occupancy tracking.",
        icon="📊"
    )

    # Top refresh bar & Peak Hour status
    col_status1, col_status2 = st.columns([3, 1])
    
    current_hour = datetime.now().hour
    current_peak = _is_peak_hour(current_hour)
    
    with col_status1:
        if current_peak:
            st.warning(f"⚡ **Peak Hours Active** ({current_hour}:00) — Dynamic rate multiplier ({PEAK_HOUR_MULTIPLIER}x) is applied.")
        else:
            st.success(f"🟢 **Regular Hours Active** ({current_hour}:00) — Standard base hourly rates apply.")
            
    with col_status2:
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.rerun()

    # Fetch real-time dashboard data
    summary = get_dashboard_summary()
    total = summary.get("total_slots", 0)
    available = summary.get("available_slots", 0)
    occupied = summary.get("occupied_slots", 0)
    reserved = summary.get("reserved_slots", 0)
    maintenance = summary.get("maintenance_slots", 0)
    occupancy_pct = summary.get("occupancy_rate_pct", summary.get("occupancy_percentage", 0.0))

    # Calculate estimated hourly revenue
    all_slots = get_all_slots()
    current_revenue = 0
    for s in all_slots:
        st_lower = s["current_status"].lower()
        if st_lower in ("occupied", "reserved"):
            rate = s["hourly_rate"]
            if current_peak:
                rate *= PEAK_HOUR_MULTIPLIER
            current_revenue += rate

    # Row 1: KPI Cards
    kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
    
    with kpi_col1:
        render_metric_card("Total Capacity", f"{total}", "Total parking bays", "🏢")
    with kpi_col2:
        render_metric_card("Available", f"{available}", f"{round(available/total*100, 1) if total else 0}% of capacity", "🟢")
    with kpi_col3:
        render_metric_card("Occupied", f"{occupied}", "Active vehicles parked", "🔴")
    with kpi_col4:
        render_metric_card("Reserved", f"{reserved}", "Upcoming reservations", "🔵")
    with kpi_col5:
        render_metric_card("Est. Revenue", f"Rs. {int(current_revenue)}", "Current hourly yield", "💰")

    st.markdown("---")

    # Row 2: Charts
    chart_col1, chart_col2 = st.columns([1.2, 0.8])
    
    # Area-wise Breakdown Chart
    areas = get_all_areas()
    area_metrics = []
    for a in areas:
        code = a["code"]
        a_slots = [s for s in all_slots if s["area_code"] == code]
        a_total = len(a_slots)
        a_avail = sum(1 for s in a_slots if s["current_status"].lower() == "available")
        a_occ = sum(1 for s in a_slots if s["current_status"].lower() == "occupied")
        a_res = sum(1 for s in a_slots if s["current_status"].lower() == "reserved")
        a_maint = sum(1 for s in a_slots if s["current_status"].lower() == "maintenance")
        a_occ_rate = round(((a_occ + a_res) / a_total * 100), 1) if a_total > 0 else 0
        
        area_metrics.append({
            "Area": f"Area {code}: {a['name']}",
            "Available": a_avail,
            "Occupied": a_occ,
            "Reserved": a_res,
            "Maintenance": a_maint,
            "Total": a_total,
            "Hourly Rate": f"Rs. {a['hourly_rate']}",
            "Distance": f"{a['distance_meters']}m",
            "Occupancy %": f"{a_occ_rate}%"
        })

    df_area = pd.DataFrame(area_metrics)

    with chart_col1:
        st.markdown("#### 🏢 Area Utilization Breakdown")
        fig_bar = go.Figure(data=[
            go.Bar(name='Available', x=df_area['Area'], y=df_area['Available'], marker_color='#10b981'),
            go.Bar(name='Occupied', x=df_area['Area'], y=df_area['Occupied'], marker_color='#ef4444'),
            go.Bar(name='Reserved', x=df_area['Area'], y=df_area['Reserved'], marker_color='#3b82f6'),
            go.Bar(name='Maintenance', x=df_area['Area'], y=df_area['Maintenance'], marker_color='#94a3b8')
        ])
        fig_bar.update_layout(
            barmode='stack',
            height=340,
            margin=dict(l=20, r=20, t=20, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            yaxis=dict(title="Number of Slots", gridcolor="#f1f5f9")
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with chart_col2:
        st.markdown("#### 🎯 Overall Status Distribution")
        donut_labels = ["Available", "Occupied", "Reserved", "Maintenance"]
        donut_values = [available, occupied, reserved, maintenance]
        donut_colors = ["#10b981", "#ef4444", "#3b82f6", "#94a3b8"]

        fig_donut = go.Figure(data=[go.Pie(
            labels=donut_labels,
            values=donut_values,
            hole=.55,
            marker=dict(colors=donut_colors)
        )])
        fig_donut.update_layout(
            height=340,
            margin=dict(l=20, r=20, t=20, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            annotations=[dict(text=f"{occupancy_pct}%<br><span style='font-size:11px'>Occupied</span>", 
                              x=0.5, y=0.5, font_size=18, showarrow=False, font_family="Inter")]
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    # Row 3: Area Summary Table
    st.markdown("#### 📋 Parking Area Detailed Metrics")
    st.dataframe(
        df_area[["Area", "Distance", "Hourly Rate", "Total", "Available", "Occupied", "Reserved", "Occupancy %"]],
        use_container_width=True,
        hide_index=True
    )
