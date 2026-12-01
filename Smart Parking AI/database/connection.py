"""
SmartPark AI - SQLite Database Connection Manager
Provides thread-safe connections, foreign key enforcement, and dictionary-style row access.
"""

import sys
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

# Ensure project root is in sys.path for direct script execution
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import DATABASE_PATH


def get_db_connection(db_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    """
    Creates and returns a connection to the SQLite database.
    
    Key settings for university viva:
    1. PRAGMA foreign_keys = ON: SQLite disables foreign keys by default.
       Enabling this ensures relational integrity (no orphaned reservations).
    2. PRAGMA journal_mode = WAL: Write-Ahead Logging allows simultaneous readers
       and a writer without locking the entire database file.
    3. row_factory = sqlite3.Row: Allows accessing columns by name like row['slot_number'].
    """
    conn = sqlite3.connect(
        str(db_path),
        check_same_thread=False,
        timeout=10.0
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def get_db_cursor(db_path: Path = DATABASE_PATH) -> Generator[sqlite3.Cursor, None, None]:
    """
    Context manager that automatically commits transactions on success
    or rolls back on exceptions, and safely closes the connection.
    
    Usage:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM parking_slots;")
            slots = cursor.fetchall()
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
