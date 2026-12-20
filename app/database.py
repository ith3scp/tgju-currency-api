"""SQLite database helpers.

Schema: one row per currency, updated on every scrape cycle.
"""

import logging
import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from .config import DATABASE_PATH

logger = logging.getLogger(__name__)

TEHRAN_TZ = ZoneInfo("Asia/Tehran")


def _connect() -> sqlite3.Connection:
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS prices (
                code       TEXT PRIMARY KEY,
                name       TEXT NOT NULL,
                price      INTEGER,
                updated_at TEXT
            )
            """
        )
    logger.info("Database ready at %s", DATABASE_PATH)


def ensure_currency(code: str, name: str) -> None:
    """Make sure a row exists for this currency (inserts default name/price NULL)."""
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO prices (code, name, price, updated_at) VALUES (?, ?, NULL, NULL)",
            (code, name),
        )


def upsert_price(code: str, name: str, price: int) -> str:
    """Insert or update the latest price of a currency. Returns updated_at timestamp."""
    updated_at = datetime.now(TEHRAN_TZ).isoformat(timespec="seconds")
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO prices (code, name, price, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                name = excluded.name,
                price = excluded.price,
                updated_at = excluded.updated_at
            """,
            (code, name, price, updated_at),
        )
    return updated_at


def get_all_prices() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT code, name, price, updated_at FROM prices ORDER BY code"
        ).fetchall()
    return [dict(row) for row in rows]


def get_price(code: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT code, name, price, updated_at FROM prices WHERE code = ?",
            (code,),
        ).fetchone()
    return dict(row) if row else None
