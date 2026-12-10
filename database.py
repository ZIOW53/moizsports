from datetime import datetime
import os
import sqlite3
from typing import Any, Dict, List, Optional

import config


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    target_path = db_path or config.DATABASE_PATH
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    os.makedirs(config.GRAPHS_DIR, exist_ok=True)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE NOT NULL,
                sport TEXT NOT NULL CHECK (sport IN ('Running', 'Swimming')),
                distance_km REAL NOT NULL CHECK (distance_km > 0),
                hours INTEGER NOT NULL CHECK (hours >= 0),
                minutes INTEGER NOT NULL CHECK (minutes >= 0 AND minutes <= 59),
                seconds INTEGER NOT NULL CHECK (seconds >= 0 AND seconds <= 59),
                total_seconds INTEGER NOT NULL CHECK (total_seconds > 0),
                speed_kmh REAL NOT NULL,
                pace_min_per_km REAL NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                theme TEXT NOT NULL DEFAULT 'light',
                time_format TEXT NOT NULL DEFAULT 'hms',
                decimal_precision INTEGER NOT NULL DEFAULT 2,
                rows_per_page INTEGER NOT NULL DEFAULT 10,
                show_gridlines INTEGER NOT NULL DEFAULT 1
            )
            """
        )

        existing = conn.execute("SELECT id FROM settings WHERE id = 1").fetchone()
        if existing is None:
            defaults = config.DEFAULT_SETTINGS
            conn.execute(
                """
                INSERT INTO settings (
                    id, theme, time_format, decimal_precision, rows_per_page, show_gridlines
                )
                VALUES (1, ?, ?, ?, ?, ?)
                """,
                (
                    defaults["theme"],
                    defaults["time_format"],
                    defaults["decimal_precision"],
                    defaults["rows_per_page"],
                    defaults["show_gridlines"],
                ),
            )
        conn.commit()


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def add_record(record_data: Dict[str, Any], db_path: Optional[str] = None) -> int:
    now = _now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO records (
                date, sport, distance_km, hours, minutes, seconds,
                total_seconds, speed_kmh, pace_min_per_km, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_data["date"],
                record_data["sport"],
                record_data["distance_km"],
                record_data["hours"],
                record_data["minutes"],
                record_data["seconds"],
                record_data["total_seconds"],
                record_data["speed_kmh"],
                record_data["pace_min_per_km"],
                now,
                now,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_record_by_id(
    record_id: int, db_path: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM records WHERE id = ?",
            (record_id,),
        ).fetchone()
        return dict(row) if row else None


def get_record_by_date(
    date_str: str, db_path: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM records WHERE date = ?",
            (date_str,),
        ).fetchone()
        return dict(row) if row else None


def get_records(
    sport: Optional[str] = None,
    search_date: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    order_desc: bool = True,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query = "SELECT * FROM records WHERE 1 = 1"
    params: List[Any] = []

    if sport and sport in config.ALLOWED_SPORTS:
        query += " AND sport = ?"
        params.append(sport)

    if search_date:
        query += " AND date = ?"
        params.append(search_date)

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND date <= ?"
        params.append(end_date)

    direction = "DESC" if order_desc else "ASC"
    query += f" ORDER BY date {direction}, id {direction}"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def update_record(
    record_id: int, record_data: Dict[str, Any], db_path: Optional[str] = None
) -> bool:
    now = _now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE records
            SET date = ?,
                sport = ?,
                distance_km = ?,
                hours = ?,
                minutes = ?,
                seconds = ?,
                total_seconds = ?,
                speed_kmh = ?,
                pace_min_per_km = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                record_data["date"],
                record_data["sport"],
                record_data["distance_km"],
                record_data["hours"],
                record_data["minutes"],
                record_data["seconds"],
                record_data["total_seconds"],
                record_data["speed_kmh"],
                record_data["pace_min_per_km"],
                now,
                record_id,
            ),
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_record(record_id: int, db_path: Optional[str] = None) -> bool:
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM records WHERE id = ?", (record_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_settings(db_path: Optional[str] = None) -> Dict[str, Any]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
        if row is None:
            return dict(config.DEFAULT_SETTINGS)
        return {
            "theme": row["theme"],
            "time_format": row["time_format"],
            "decimal_precision": int(row["decimal_precision"]),
            "rows_per_page": int(row["rows_per_page"]),
            "show_gridlines": int(row["show_gridlines"]),
        }


def update_settings(
    new_settings: Dict[str, Any], db_path: Optional[str] = None
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE settings
            SET theme = ?,
                time_format = ?,
                decimal_precision = ?,
                rows_per_page = ?,
                show_gridlines = ?
            WHERE id = 1
            """,
            (
                new_settings["theme"],
                new_settings["time_format"],
                int(new_settings["decimal_precision"]),
                int(new_settings["rows_per_page"]),
                int(new_settings["show_gridlines"]),
            ),
        )
        conn.commit()
