from __future__ import annotations

import sqlite3
from flask import current_app, g

from app.services.schema_loader import schema_text


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        db_path = current_app.config["DATABASE"]
        conn = sqlite3.connect(
            db_path,
            detect_types=sqlite3.PARSE_DECLTYPES,
            timeout=5.0,
            isolation_level="DEFERRED",
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(e=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    script = schema_text()
    try:
        if current_app.config["DATABASE"] != ":memory:":
            db.execute("PRAGMA journal_mode = WAL")
        db.executescript(script)
        db.commit()
    except sqlite3.Error:
        db.rollback()
        raise
