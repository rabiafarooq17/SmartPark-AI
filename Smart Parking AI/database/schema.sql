-- ====================================================================
-- SmartPark AI - SQLite Database Relational Schema
-- ====================================================================

PRAGMA foreign_keys = ON;

-- 1. Parking Areas (e.g., Area A - Premium, Area B - Central)
CREATE TABLE IF NOT EXISTS parking_areas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,             -- Unique area code: 'A', 'B', 'C', 'D'
    name TEXT NOT NULL,                    -- Human-friendly name
    hourly_rate REAL NOT NULL,             -- Base rate in Rs. per hour
    distance_meters INTEGER NOT NULL,      -- Walking distance to main entrance in meters
    total_slots INTEGER NOT NULL,          -- Capacity
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. Parking Slots (individual physical bays)
CREATE TABLE IF NOT EXISTS parking_slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_number TEXT UNIQUE NOT NULL,      -- E.g. 'A-01', 'A-02'
    area_id INTEGER NOT NULL,              -- Foreign key referencing parking_areas
    slot_type TEXT NOT NULL DEFAULT 'standard', -- 'standard', 'ev', 'handicapped', 'compact'
    current_status TEXT NOT NULL DEFAULT 'available', -- 'available', 'occupied', 'reserved', 'maintenance'
    has_ev_charger INTEGER NOT NULL DEFAULT 0,  -- 1 if EV charger equipped, else 0
    is_handicapped INTEGER NOT NULL DEFAULT 0,  -- 1 if reserved for disabled access, else 0
    notes TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (area_id) REFERENCES parking_areas (id) ON DELETE CASCADE,
    CHECK (current_status IN ('available', 'occupied', 'reserved', 'maintenance'))
);

-- 3. Users (drivers and administrators)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    role TEXT NOT NULL DEFAULT 'driver',   -- 'driver' or 'admin'
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CHECK (role IN ('driver', 'admin'))
);

-- 4. Reservations (booking records with time ranges and anti-collision tracking)
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_code TEXT UNIQUE NOT NULL, -- E.g. 'RES-A01-1042'
    user_id INTEGER NOT NULL,
    slot_id INTEGER NOT NULL,
    start_time DATETIME NOT NULL,          -- Format: 'YYYY-MM-DD HH:MM:SS'
    end_time DATETIME NOT NULL,            -- Format: 'YYYY-MM-DD HH:MM:SS'
    total_hours REAL NOT NULL,
    hourly_rate REAL NOT NULL,
    total_fee REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'confirmed', -- 'confirmed', 'active', 'completed', 'cancelled'
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (slot_id) REFERENCES parking_slots (id) ON DELETE RESTRICT,
    CHECK (status IN ('confirmed', 'active', 'completed', 'cancelled')),
    CHECK (end_time > start_time)
);

-- 5. Occupancy History (time-series dataset for Machine Learning training)
CREATE TABLE IF NOT EXISTS occupancy_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    area_id INTEGER NOT NULL,
    timestamp DATETIME NOT NULL,
    occupied_count INTEGER NOT NULL,
    total_slots INTEGER NOT NULL,
    occupancy_rate REAL NOT NULL,          -- 0.0 to 1.0 (e.g., 0.85 = 85% full)
    hour_of_day INTEGER NOT NULL,          -- Feature for ML: 0 to 23
    day_of_week INTEGER NOT NULL,          -- Feature for ML: 0 (Mon) to 6 (Sun)
    is_weekend INTEGER NOT NULL,           -- Feature for ML: 1 for Sat/Sun, else 0
    weather_condition TEXT NOT NULL DEFAULT 'Clear', -- Feature for ML: 'Clear', 'Rainy', 'Cloudy'
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (area_id) REFERENCES parking_areas (id) ON DELETE CASCADE
);

-- 6. Agent Activity Logs (audit trail for AI Agent actions and Viva demonstration)
CREATE TABLE IF NOT EXISTS agent_activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    user_prompt TEXT NOT NULL,             -- What user asked
    agent_mode TEXT NOT NULL,              -- 'offline' or 'llm'
    intent_detected TEXT,                  -- E.g. 'find_cheapest', 'reserve_slot'
    tools_called TEXT,                     -- JSON list of tools invoked
    tool_results TEXT,                     -- JSON result from tools
    recommendation_given TEXT,             -- Explanation provided to user
    booking_status TEXT,                   -- 'confirmed', 'cancelled', 'info_only', 'rejected'
    reasoning_summary TEXT,                -- Human-readable step-by-step logic
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
);

-- Optimization Indexes
CREATE INDEX IF NOT EXISTS idx_slots_area ON parking_slots (area_id);
CREATE INDEX IF NOT EXISTS idx_slots_status ON parking_slots (current_status);
CREATE INDEX IF NOT EXISTS idx_reservations_slot_times ON reservations (slot_id, start_time, end_time, status);
CREATE INDEX IF NOT EXISTS idx_reservations_user ON reservations (user_id);
CREATE INDEX IF NOT EXISTS idx_occupancy_area_time ON occupancy_history (area_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON agent_activity_logs (timestamp);
