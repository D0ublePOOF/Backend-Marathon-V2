import json
import sqlite3
from contextlib import closing
from pathlib import Path

ARCHIVE = json.loads(Path(__file__).with_name("historical_accounts.json").read_text(encoding="utf-8"))


def install_archive(database, label):
    """Load a synthetic old ledger recorded at the named business handover."""
    state = ARCHIVE["states"][label]
    with closing(sqlite3.connect(database, timeout=5)) as db, db:
        # This judge's archive cases share only a dedicated set of synthetic accounts.
        # Clear all of them so each case also runs correctly on its own or in another order.
        db.execute("BEGIN IMMEDIATE")
        tenants = ARCHIVE["tenants"]
        placeholders = ", ".join("?" for _ in tenants)
        for table, catalogue in ARCHIVE["tables"].items():
            db.execute(f'DELETE FROM "{table}" WHERE tenant IN ({placeholders})', tenants)
            selected = state["tables"].get(table, [])
            if selected:
                columns = ", ".join(f'"{name}"' for name in catalogue["columns"])
                values = ", ".join("?" for _ in catalogue["columns"])
                db.executemany(f'INSERT INTO "{table}" ({columns}) VALUES ({values})',
                               [catalogue["rows"][index] for index in selected])
    return state["given"]


def reply_tuples(items):
    """Recover HTTP status/body pairs stored in JSON examples."""
    if not isinstance(items, list):
        return items
    if len(items) == 2 and isinstance(items[0], int) and isinstance(items[1], dict):
        return tuple(items)
    return [reply_tuples(item) for item in items]
