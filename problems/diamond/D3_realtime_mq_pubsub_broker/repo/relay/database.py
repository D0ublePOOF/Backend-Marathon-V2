import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def open_spool(file):
    db = sqlite3.connect(file, timeout=0.08, isolation_level=None)
    migrations = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "schema").glob("*.sql")))
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        deadline = time.monotonic() + 2.8
        while True:
            try:
                db.execute("PRAGMA journal_mode=WAL").fetchone()
                db.executescript("BEGIN IMMEDIATE;\n" + migrations + "\nCOMMIT;")
                break
            except sqlite3.OperationalError as err:
                db.rollback()
                if (err.sqlite_errorcode & 255) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    raise
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.015)
        db.execute("PRAGMA busy_timeout=3000")
        return db
    except BaseException:
        db.close()
        raise
