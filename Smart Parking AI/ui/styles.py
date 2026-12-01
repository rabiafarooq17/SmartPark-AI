"""
SmartPark AI - Custom CSS Styling
Provides a clean, modern Smart City SaaS interface for Streamlit.
"""

CUSTOM_CSS = """
<style>
    /* Global font and background enhancements */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Metric Card Styling */
    .metric-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        margin-bottom: 12px;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.08);
    }
    .metric-title {
        font-size: 0.82rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748b;
        margin-bottom: 4px;
    }
    .metric-value {
        font-size: 1.85rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.2;
    }
    .metric-subtitle {
        font-size: 0.78rem;
        color: #94a3b8;
        margin-top: 4px;
    }

    /* Status Badges */
    .badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        text-align: center;
    }
    .badge-available { background-color: #dcfce7; color: #15803d; border: 1px solid #bbf7d0; }
    .badge-occupied  { background-color: #fee2e2; color: #b91c1c; border: 1px solid #fecaca; }
    .badge-reserved  { background-color: #dbeafe; color: #1d4ed8; border: 1px solid #bfdbfe; }
    .badge-maintenance { background-color: #f1f5f9; color: #475569; border: 1px solid #e2e8f0; }

    /* Parking Slot Visual Tile */
    .slot-tile {
        border-radius: 10px;
        padding: 12px 8px;
        text-align: center;
        font-weight: 700;
        margin-bottom: 8px;
        border: 2px solid transparent;
        cursor: pointer;
        transition: transform 0.15s ease;
    }
    .slot-tile:hover {
        transform: scale(1.04);
    }
    .slot-avail {
        background-color: #ecfdf5;
        border-color: #10b981;
        color: #065f46;
    }
    .slot-occ {
        background-color: #fef2f2;
        border-color: #ef4444;
        color: #991b1b;
    }
    .slot-res {
        background-color: #eff6ff;
        border-color: #3b82f6;
        color: #1e40af;
    }
    .slot-maint {
        background-color: #f8fafc;
        border-color: #94a3b8;
        color: #475569;
    }

    /* Recommendation Result Card */
    .rec-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 5px solid #2563eb;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 14px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }

    /* Chat bubble styling */
    .chat-bubble-user {
        background-color: #2563eb;
        color: #ffffff;
        border-radius: 16px 16px 2px 16px;
        padding: 12px 16px;
        margin-bottom: 10px;
        max-width: 80%;
        margin-left: auto;
    }
    .chat-bubble-agent {
        background-color: #f1f5f9;
        color: #0f172a;
        border-radius: 16px 16px 16px 2px;
        padding: 14px 18px;
        margin-bottom: 10px;
        max-width: 85%;
        border: 1px solid #e2e8f0;
    }
</style>
"""
