"""SQLite persistence for SmartPark. No external ORM required."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "smartpark.db"
DB_PATH = Path(os.environ.get("SMARTPARK_DB_PATH", str(DEFAULT_DB_PATH)))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize() -> None:
    with connect() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS parking_spaces (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                sensor_id TEXT NOT NULL UNIQUE,
                is_occupied INTEGER NOT NULL DEFAULT 0 CHECK(is_occupied IN (0, 1)),
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS occupancy_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                space_id INTEGER NOT NULL REFERENCES parking_spaces(id),
                is_occupied INTEGER NOT NULL CHECK(is_occupied IN (0, 1)),
                recorded_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_occupancy_events_space_time
                ON occupancy_events(space_id, recorded_at DESC);
        """)
        timestamp = utc_now()
        db.executemany(
            "INSERT OR IGNORE INTO parking_spaces (id, name, sensor_id, is_occupied, updated_at) VALUES (?, ?, ?, 0, ?)",
            [(1, "Space A1", "esp32-01", timestamp),
             (2, "Space A2", "esp32-02", timestamp),
             (3, "Space A3", "esp32-03", timestamp)],
        )


def serialize_space(row: sqlite3.Row) -> dict:
    result = dict(row)
    result["is_occupied"] = bool(result["is_occupied"])
    return result


def list_spaces() -> list[dict]:
    with connect() as db:
        return [serialize_space(row) for row in db.execute(
            "SELECT * FROM parking_spaces ORDER BY id"
        ).fetchall()]


def get_space(space_id: int) -> dict | None:
    with connect() as db:
        row = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (space_id,)).fetchone()
        return serialize_space(row) if row else None


def set_occupancy(space_id: int, is_occupied: bool) -> tuple[dict | None, bool]:
    """Atomically update state; insert history only if the value changed."""
    with connect() as db:
        # Acquire a write lock before reading the previous value to avoid lost updates.
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (space_id,)).fetchone()
        if row is None:
            return None, False
        changed = bool(row["is_occupied"]) != is_occupied
        if changed:
            now = utc_now()
            db.execute(
                "UPDATE parking_spaces SET is_occupied = ?, updated_at = ? WHERE id = ?",
                (int(is_occupied), now, space_id),
            )
            db.execute(
                "INSERT INTO occupancy_events (space_id, is_occupied, recorded_at) VALUES (?, ?, ?)",
                (space_id, int(is_occupied), now),
            )
            row = db.execute("SELECT * FROM parking_spaces WHERE id = ?", (space_id,)).fetchone()
        return serialize_space(row), changed


def get_history(space_id: int, limit: int = 100) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            "SELECT id, space_id, is_occupied, recorded_at FROM occupancy_events "
            "WHERE space_id = ? ORDER BY recorded_at DESC, id DESC LIMIT ?",
            (space_id, limit),
        ).fetchall()
        return [{**dict(row), "is_occupied": bool(row["is_occupied"])} for row in rows]
