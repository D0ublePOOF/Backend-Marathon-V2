import os
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def open_store():
    schema = "\n".join(path.read_text(encoding="utf-8")
                       for path in sorted((ROOT / "sql" / "schema").glob("*.sql")))
    migration = "BEGIN IMMEDIATE;\n" + schema + "\nCOMMIT;"
    db = sqlite3.connect(os.environ["SERVICE_DB"], isolation_level=None, timeout=2.5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=100")
        deadline = time.monotonic() + 2.5
        while True:
            try:
                db.execute("PRAGMA journal_mode=WAL").fetchone()
                db.executescript(migration)
                break
            except sqlite3.OperationalError as error:
                db.rollback()
                code = getattr(error, "sqlite_errorcode", 0) & 255
                if code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.025)
        db.execute("PRAGMA busy_timeout=2500")
        return db
    except BaseException:
        db.close()
        raise
