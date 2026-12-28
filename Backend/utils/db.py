"""Campus Pulse — database connections.

Each institution has its own database (see services/tenant_service.py): a SQLite
file locally, or its own PostgreSQL schema when DATABASE_URL points to Postgres
(see storage/db_engine.py). Rows can be read by column name on both engines.
"""

import os
import sqlite3
from storage import db_engine
from pathlib import Path
from typing import Any, Dict, Optional

BACKEND_DIR = Path(__file__).resolve().parent.parent


def get_db_path() -> str:
    """Configured path of the main SQLite database."""
    raw = os.environ.get("DATABASE_PATH", "storage/campus_pulse.db")
    p = Path(raw)
    if not p.is_absolute():
        p = (BACKEND_DIR / p).resolve()
    return str(p)


def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys on and named-column rows."""
    conn = db_engine.connect(db_path or get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def check_db_connectivity() -> Dict[str, Any]:
    """Health check verifying live database connectivity."""
    try:
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT 1 AS alive").fetchone()
            is_alive = bool(row and row["alive"] == 1)
            return {
                "status": "healthy" if is_alive else "unhealthy",
                "engine": db_engine.engine_name(),
                "connected": is_alive,
            }
        finally:
            conn.close()
    except Exception as e:
        return {"status": "error", "engine": db_engine.engine_name(), "connected": False, "error": str(e)}
