import sqlite3
import time
from pathlib import Path


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=0.08)
    db.row_factory = sqlite3.Row
    schema = "\n".join(sql.read_text("utf-8") for sql in sorted(Path("db/schema").glob("*.sql")))
    deadline = time.monotonic() + 2.5
    try:
        while True:
            try:
                db.execute("PRAGMA journal_mode=WAL").fetchone()
                db.executescript("BEGIN IMMEDIATE;\n" + schema + "\nCOMMIT;")
                break
            except sqlite3.OperationalError as exc:
                db.rollback()
                if (exc.sqlite_errorcode & 255) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.012)
        db.execute("PRAGMA busy_timeout=2500")
        return db
    except BaseException:
        db.close()
        raise
