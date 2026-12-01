"""
SmartPark AI - Synthetic Parking Data Generator
=============================================================================
ACADEMIC NOTE FOR UNIVERSITY VIVA:
This script generates realistic synthetic parking occupancy records for educational
demonstration. In real-world smart cities, this data originates from IoT ultrasonic,
magnetic or camera sensors in the parking bays. For university viva and testing,
this synthetic data simulates realistic human commuter and shopper patterns across
weekdays, weekends, rush hours, and different parking zones.

How this data will be used in Phase 2:
-------------------------------------
1. Scikit-learn Random Forest Regressor will use temporal features (hour, day of week,
   is_weekend, area_id) to predict expected parking occupancy percentage.
2. The agent tools will query this trained model to answer user questions such as:
   "Which area will be less crowded at 5 PM today?" or "Will Area A have free slots at 9 AM?"
=============================================================================
"""

import math
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from config import BASE_DIR, DATABASE_PATH, PARKING_AREAS
from database.connection import get_db_connection


def calculate_base_occupancy_ratio(hour: int, day_of_week: int, area_code: str, weather: str = "Clear") -> float:
    """
    Computes a realistic human-activity occupancy baseline (0.0 to 1.0).
    
    Weekday pattern (Mon-Fri, day 0-4):
    - Night lull (00:00 - 06:00): 5% - 15%
    - Morning arrival peak (08:00 - 10:00): 80% - 95%
    - Lunch slight dip/rise (12:00 - 14:00): 75% - 85%
    - Evening departure/shopping peak (17:00 - 19:30): 80% - 90%
    - Late night decay (21:00 - 23:00): drops back to 15%
    
    Weekend pattern (Sat-Sun, day 5-6):
    - Late wake-up (low until 11:00 AM)
    - Afternoon shopping and dining peak (13:00 - 18:00): 70% - 85%
    - Gradual evening taper
    """
    is_weekend = 1 if day_of_week in [5, 6] else 0

    if not is_weekend:
        # Weekday dual-peak curve
        if 0 <= hour <= 5:
            base = 0.08 + 0.01 * hour
        elif 6 <= hour <= 7:
            base = 0.25 + 0.20 * (hour - 6)
        elif 8 <= hour <= 10:
            # Morning rush
            base = 0.82 + 0.10 * math.sin((hour - 8) * math.pi / 2)
        elif 11 <= hour <= 15:
            # Midday plateau
            base = 0.75 + 0.05 * math.cos((hour - 11) * math.pi / 4)
        elif 16 <= hour <= 19:
            # Evening rush / shopping
            base = 0.85 + 0.08 * math.sin((hour - 16) * math.pi / 3)
        else:
            # Night decay (20 - 23)
            base = 0.50 - 0.10 * (hour - 20)
    else:
        # Weekend single broad afternoon peak
        if 0 <= hour <= 8:
            base = 0.10
        elif 9 <= hour <= 11:
            base = 0.30 + 0.15 * (hour - 9)
        elif 12 <= hour <= 18:
            base = 0.70 + 0.12 * math.sin((hour - 12) * math.pi / 6)
        else:
            base = 0.45 - 0.08 * (hour - 18)

    # Area-specific adjustments
    if area_code == "A":
        # Premium entrance fills fastest and highest
        base += 0.08
    elif area_code == "B":
        # Central standard
        base += 0.02
    elif area_code == "C":
        # Budget/economy area has more steady, less sharp peaks
        base = base * 0.85 + 0.10
    elif area_code == "D":
        # EV area peaks in morning charging sessions
        if 8 <= hour <= 13:
            base += 0.10

    # Weather adjustments
    if weather == "Rainy":
        if area_code in ["A", "D"]:
            # Drivers strongly favor covered or close bays in bad weather
            base += 0.08
        else:
            base -= 0.03
    elif weather == "Cloudy":
        base += 0.01

    # Add realistic stochastic Gaussian noise (+- 4%)
    noise = random.gauss(0, 0.035)
    occupancy = base + noise

    # Clip strictly between 0.03 (at least 3% baseline) and 0.98 (rarely 100% full)
    return max(0.03, min(0.98, occupancy))


def generate_synthetic_data(days: int = 60) -> pd.DataFrame:
    """
    Generates 60 days of hourly parking usage across all parking areas.
    Total records = 60 days * 24 hours * 4 areas = 5,760 observations.
    """
    print(f"[*] Generating {days} days of synthetic parking occupancy records...")
    records = []
    
    # End timestamp = top of the current hour
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    start_time = now - timedelta(days=days)

    conn = get_db_connection(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Get area IDs from DB
    cursor.execute("SELECT id, code, total_slots FROM parking_areas ORDER BY id ASC;")
    areas = cursor.fetchall()
    
    if not areas:
        conn.close()
        raise RuntimeError("No parking areas found in DB! Please run database/init_db.py first.")

    # Generate daily weather dictionary so weather persists logically across hours of the same day
    weather_choices = ["Clear", "Rainy", "Cloudy"]
    weather_weights = [0.70, 0.12, 0.18]

    current = start_time
    daily_weather_cache = {}

    while current <= now:
        date_key = current.strftime("%Y-%m-%d")
        if date_key not in daily_weather_cache:
            daily_weather_cache[date_key] = random.choices(weather_choices, weights=weather_weights, k=1)[0]
        weather = daily_weather_cache[date_key]

        hour = current.hour
        day_of_week = current.weekday()
        is_weekend = 1 if day_of_week in [5, 6] else 0
        ts_str = current.strftime("%Y-%m-%d %H:%M:%S")

        for area in areas:
            area_id = area["id"]
            code = area["code"]
            total_slots = area["total_slots"]

            ratio = calculate_base_occupancy_ratio(hour, day_of_week, code, weather=weather)
            occupied_count = int(round(ratio * total_slots))
            occupied_count = max(0, min(total_slots, occupied_count))
            final_ratio = round(occupied_count / total_slots, 4)

            records.append({
                "area_id": area_id,
                "area_code": code,
                "timestamp": ts_str,
                "occupied_count": occupied_count,
                "total_slots": total_slots,
                "occupancy_rate": final_ratio,
                "hour_of_day": hour,
                "day_of_week": day_of_week,
                "is_weekend": is_weekend,
                "weather_condition": weather
            })

        current += timedelta(hours=1)

    df = pd.DataFrame(records)
    print(f"[+] Successfully generated {len(df):,} synthetic occupancy records.")

    # 1. Insert into SQLite occupancy_history table
    print("[*] Inserting records into SQLite occupancy_history table...")
    cursor.execute("DELETE FROM occupancy_history;")  # Clean existing before populating
    
    insert_data = [
        (
            row["area_id"], row["timestamp"], row["occupied_count"],
            row["total_slots"], row["occupancy_rate"], row["hour_of_day"],
            row["day_of_week"], row["is_weekend"], row["weather_condition"]
        )
        for _, row in df.iterrows()
    ]
    
    cursor.executemany("""
        INSERT INTO occupancy_history (
            area_id, timestamp, occupied_count, total_slots,
            occupancy_rate, hour_of_day, day_of_week, is_weekend, weather_condition
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, insert_data)
    conn.commit()
    conn.close()
    print("[+] SQLite occupancy_history table populated.")

    # 2. Export CSV artifact for transparent inspection
    csv_path = BASE_DIR / "data" / "synthetic_occupancy.csv"
    df.to_csv(csv_path, index=False)
    print(f"[+] Exported CSV dataset to: {csv_path}")

    return df


if __name__ == "__main__":
    generate_synthetic_data(days=60)
