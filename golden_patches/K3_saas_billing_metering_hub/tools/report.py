import json
import sqlite3
import sys
from pathlib import Path


def run(database, name):
    reports = {p.stem: p for p in Path("reports").glob("*.sql")}
    uri = Path(database).resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        db.row_factory = sqlite3.Row
        if name in {"collection_cashbook", "collection_due", "collection_coverage", "collection_void_exposure"}:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"collection_plan", "collection_payment"}.issubset(tables):
                if name == "collection_coverage":
                    legacy = ("SELECT tenant, period, id AS invoice, voided, NULL AS plan, "
                              "CAST(amount AS TEXT) AS principal FROM invoice ORDER BY tenant, period, id")
                    return [dict(row) for row in db.execute(legacy)]
                return []
        query = reports[name].read_text("utf-8")
        if name == "volume" and not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='meter_rollup'").fetchone():
            query = "SELECT tenant,period,sum(quantity) AS units FROM usage GROUP BY tenant,period"
        return [dict(row) for row in db.execute(query)]


if __name__ == "__main__":
    print(json.dumps(run(*sys.argv[1:]), ensure_ascii=False))
