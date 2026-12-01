"""
SmartPark AI - Interactive Parking Map Page
Provides a visual bay-by-bay interface to inspect slot statuses, EV chargers, and book directly.
"""

import sys
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ui.components import render_header
from ui.visual_map import render_parking_map


def render_parking_map_page():
    """Renders the facility parking map view."""
    render_header(
        title="Visual Parking Facility Map",
        subtitle="Live 2D map of all parking slots. Click any slot to inspect features, rates, or make a reservation.",
        icon="🗺️"
    )

    # Render interactive map component
    render_parking_map(allow_booking=True)
