from pathlib import Path
from pricing import read_register

QUERY = Path("db/review/month.sql").read_text(encoding="utf-8")


def count(db, tenant, period):
    marks = db.execute(QUERY, (tenant, period))
    frames = []
    current = None
    for mark in marks:
        if mark["meter"] != current:
            frames.append("meter")
            current = mark["meter"]
        frames.append(f"{mark['value']} {mark['billable']}")
    return read_register("review\n" + "\n".join(frames) + "\n")
