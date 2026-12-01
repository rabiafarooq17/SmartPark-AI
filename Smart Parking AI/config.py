"""
SmartPark AI - Configuration & Global Constants
Centralizes application settings, paths, pricing parameters, and environment variables.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Load variables from .env file if it exists
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "parking.db")))
MODELS_DIR = BASE_DIR / "ml" / "models"

# Ensure data and models directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Application & Viva Settings
APP_NAME = "SmartPark AI"
APP_TAGLINE = "Intelligent AI-Powered Parking Management Agent"
CURRENCY = "Rs."

# AI Engine Settings
# Options: 'offline' (rule-based local fallback), 'gemini', 'openai'
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "offline").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Admin credentials for viva demonstration
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# Slot Status Constants
STATUS_AVAILABLE = "available"
STATUS_OCCUPIED = "occupied"
STATUS_RESERVED = "reserved"
STATUS_MAINTENANCE = "maintenance"

ALL_STATUSES = [STATUS_AVAILABLE, STATUS_OCCUPIED, STATUS_RESERVED, STATUS_MAINTENANCE]

# Standard pricing rules (for transparent fee calculations)
DEFAULT_HOURLY_RATE = 50.0  # Base rate per hour in Rs.
PEAK_HOUR_MULTIPLIER = 1.25  # 25% surge during peak traffic (8-10 AM, 5-8 PM)
PEAK_HOURS = [(8, 10), (17, 20)]

# Parking Areas definition
PARKING_AREAS = [
    {
        "code": "A",
        "name": "Area A - Premium Entrance",
        "hourly_rate": 80.0,
        "distance_meters": 15,
        "total_slots": 10,
        "description": "Closest to main shopping and office entrance with wide spaces."
    },
    {
        "code": "B",
        "name": "Area B - Central Standard",
        "hourly_rate": 50.0,
        "distance_meters": 45,
        "total_slots": 12,
        "description": "Standard parking bays with direct covered walkway access."
    },
    {
        "code": "C",
        "name": "Area C - Budget & Long Stay",
        "hourly_rate": 30.0,
        "distance_meters": 110,
        "total_slots": 14,
        "description": "Economical parking spaces suited for full-day and multi-day parking."
    },
    {
        "code": "D",
        "name": "Area D - Covered & EV Charging",
        "hourly_rate": 65.0,
        "distance_meters": 60,
        "total_slots": 8,
        "description": "Covered weather protection with integrated EV charging pedestals."
    }
]
