"""
SmartPark AI - Reusable UI Components
Provides styled, reusable Streamlit components for cards, badges, and headers.
"""

import streamlit as st


def render_header(title: str, subtitle: str = "", icon: str = "🚗"):
    """
    Renders a unified, modern page header with title and subtitle.
    """
    st.markdown(
        f"""
        <div style="margin-bottom: 20px; padding-bottom: 12px; border-bottom: 1px solid #e2e8f0;">
            <h1 style="font-size: 2rem; font-weight: 700; color: #0f172a; margin-bottom: 4px; display: flex; align-items: center; gap: 10px;">
                <span>{icon}</span> <span>{title}</span>
            </h1>
            <p style="font-size: 1rem; color: #64748b; margin: 0;">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_metric_card(title: str, value: str, subtitle: str = "", icon: str = ""):
    """
    Renders a clean SaaS metric card with an icon and value.
    """
    icon_html = f"<span style='font-size: 1.25rem; margin-right: 6px;'>{icon}</span>" if icon else ""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">{icon_html}{title}</div>
            <div class="metric-value">{value}</div>
            {f'<div class="metric-subtitle">{subtitle}</div>' if subtitle else ''}
        </div>
        """,
        unsafe_allow_html=True
    )


def render_status_badge(status: str) -> str:
    """
    Returns an HTML string for a colored status badge.
    """
    status_lower = str(status).lower()
    badge_class = {
        "available": "badge-available",
        "occupied": "badge-occupied",
        "reserved": "badge-reserved",
        "maintenance": "badge-maintenance",
        "active": "badge-available",
        "completed": "badge-maintenance",
        "cancelled": "badge-occupied"
    }.get(status_lower, "badge-maintenance")
    
    icon_map = {
        "available": "🟢 Available",
        "occupied": "🔴 Occupied",
        "reserved": "🔵 Reserved",
        "maintenance": "⚪ Maintenance",
        "active": "🟢 Active",
        "completed": "⚪ Completed",
        "cancelled": "🔴 Cancelled"
    }
    label = icon_map.get(status_lower, status.title())
    return f'<span class="badge {badge_class}">{label}</span>'


def render_agent_mode_badge(provider_type: str, model_name: str = ""):
    """
    Renders a status badge showing whether the AI Agent is running in Online LLM mode or Offline mode.
    """
    is_offline = "offline" in provider_type.lower()
    bg = "#fef3c7" if is_offline else "#dcfce7"
    color = "#92400e" if is_offline else "#166534"
    border = "#fde68a" if is_offline else "#bbf7d0"
    icon = "⚡" if not is_offline else "🛡️"
    mode_text = f"Online LLM ({model_name})" if not is_offline else "100% Offline Intelligent Agent"

    st.markdown(
        f"""
        <div style="background-color: {bg}; border: 1px solid {border}; color: {color}; 
                    padding: 6px 12px; border-radius: 8px; font-size: 0.82rem; font-weight: 600; 
                    display: inline-flex; align-items: center; gap: 6px; margin-bottom: 12px;">
            <span>{icon}</span> <span>Mode: {mode_text}</span>
        </div>
        """,
        unsafe_allow_html=True
    )
