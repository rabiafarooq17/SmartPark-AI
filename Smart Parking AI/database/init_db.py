"""
SmartPark AI - Database Initialization & Seeding Script
Creates tables from schema.sql and populates initial parking areas, slots, and demo users.
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    DATABASE_PATH,
    BASE_DIR,
    PARKING_AREAS,
    STATUS_AVAILABLE,
    STATUS_OCCUPIED,
    STATUS_RESERVED,
    STATUS_MAINTENANCE
)
from database.connection import get_db_connection


def initialize_database(force: bool = False):
    """
    Creates all SQLite tables and seeds initial realistic parking bays and demo accounts.
    """
    schema_file = BASE_DIR / "database" / "schema.sql"
    if not schema_file.exists():
        raise FileNotFoundError(f"Schema file not found at: {schema_file}")

    print(f"[*] Initializing database at: {DATABASE_PATH}")

    # Ensure parent directory exists
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    if force and DATABASE_PATH.exists():
        print("[*] Force mode: removing existing database for clean schema regeneration...")
        try:
            DATABASE_PATH.unlink()
        except Exception:
            pass

    conn = get_db_connection(DATABASE_PATH)
    cursor = conn.cursor()

    try:
        # Read and run schema.sql
        with open(schema_file, "r", encoding="utf-8") as f:
            schema_sql = f.read()
        cursor.executescript(schema_sql)
        print("[+] Schema tables created successfully.")

        # Check if already seeded
        cursor.execute("SELECT COUNT(*) FROM parking_areas;")
        areas_count = cursor.fetchone()[0]

        if areas_count > 0 and not force:
            print(f"[!] Database already seeded with {areas_count} areas. Skipping seed. (Use --force to reset)")
            return

        if force:
            print("[*] Clearing existing seed data...")
            cursor.execute("DELETE FROM reservations;")
            cursor.execute("DELETE FROM parking_slots;")
            cursor.execute("DELETE FROM parking_areas;")
            cursor.execute("DELETE FROM users;")
            cursor.execute("DELETE FROM agent_activity_logs;")
            try:
                cursor.execute("DELETE FROM sqlite_sequence;")
            except Exception:
                pass

        # 1. Seed Parking Areas
        print("[*] Seeding parking areas...")
        area_id_map = {}
        for area in PARKING_AREAS:
            cursor.execute("""
                INSERT INTO parking_areas (code, name, hourly_rate, distance_meters, total_slots, description)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (
                area["code"],
                area["name"],
                area["hourly_rate"],
                area["distance_meters"],
                area["total_slots"],
                area["description"]
            ))
            area_id_map[area["code"]] = cursor.lastrowid
        print(f"[+] Seeded {len(PARKING_AREAS)} parking areas.")

        # 2. Seed Parking Slots
        print("[*] Seeding parking slots across areas...")
        slots_to_seed = []

        # Area A: 10 slots (Premium, close to entrance)
        # A-01, A-02 EV; A-03 Handicapped; A-04 Occupied; A-05 Reserved
        for i in range(1, 11):
            num = f"A-{i:02d}"
            ev = 1 if i in [1, 2] else 0
            handicapped = 1 if i == 3 else 0
            status = STATUS_AVAILABLE
            if i == 4:
                status = STATUS_OCCUPIED
            elif i == 5:
                status = STATUS_RESERVED
            slots_to_seed.append((num, area_id_map["A"], "premium" if ev else "standard", status, ev, handicapped))

        # Area B: 12 slots (Central standard)
        # B-03, B-07 Occupied
        for i in range(1, 13):
            num = f"B-{i:02d}"
            status = STATUS_AVAILABLE
            if i in [3, 7]:
                status = STATUS_OCCUPIED
            slots_to_seed.append((num, area_id_map["B"], "standard", status, 0, 0))

        # Area C: 14 slots (Budget & Long Stay)
        # C-02, C-05 Occupied; C-14 Maintenance
        for i in range(1, 15):
            num = f"C-{i:02d}"
            status = STATUS_AVAILABLE
            if i in [2, 5]:
                status = STATUS_OCCUPIED
            elif i == 14:
                status = STATUS_MAINTENANCE
            slots_to_seed.append((num, area_id_map["C"], "economy", status, 0, 0))

        # Area D: 8 slots (Covered & EV Charging)
        # All slots have EV chargers; D-02 Occupied
        for i in range(1, 9):
            num = f"D-{i:02d}"
            status = STATUS_AVAILABLE
            if i == 2:
                status = STATUS_OCCUPIED
            slots_to_seed.append((num, area_id_map["D"], "ev", status, 1, 0))

        cursor.executemany("""
            INSERT INTO parking_slots (slot_number, area_id, slot_type, current_status, has_ev_charger, is_handicapped)
            VALUES (?, ?, ?, ?, ?, ?);
        """, slots_to_seed)
        print(f"[+] Seeded {len(slots_to_seed)} parking slots.")

        # 3. Seed Demo Users
        print("[*] Seeding demo users...")
        users = [
            ("driver_ali", "Ali Ahmed (Student Driver)", "ali.student@uni.edu", "0300-1234567", "driver"),
            ("driver_sara", "Sara Khan", "sara.k@gmail.com", "0312-7654321", "driver"),
            ("admin", "System Administrator", "admin@smartpark.ai", "0333-9999999", "admin")
        ]
        cursor.executemany("""
            INSERT INTO users (username, full_name, email, phone, role)
            VALUES (?, ?, ?, ?, ?);
        """, users)
        print(f"[+] Seeded {len(users)} demo users.")

        # 4. Seed an initial active reservation for demo purposes
        cursor.execute("SELECT id FROM users WHERE username = 'driver_ali';")
        user_row = cursor.fetchone()
        cursor.execute("SELECT id FROM parking_slots WHERE slot_number = 'A-05';")
        slot_row = cursor.fetchone()

        if user_row and slot_row:
            cursor.execute("""
                INSERT INTO reservations (
                    reservation_code, user_id, slot_id, start_time, end_time,
                    total_hours, hourly_rate, total_fee, status
                ) VALUES ('RES-A05-1001', ?, ?, datetime('now', '-1 hour'), datetime('now', '+2 hours'), 3.0, 80.0, 240.0, 'confirmed');
            """, (user_row[0], slot_row[0]))
            print("[+] Seeded 1 demo active reservation (RES-A05-1001).")

        conn.commit()
        print("\n[SUCCESS] SmartPark AI database initialized successfully!")

    except Exception as e:
        conn.rollback()
        print(f"\n[ERROR] Failed to initialize database: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    force_reset = "--force" in sys.argv
    initialize_database(force=force_reset)
