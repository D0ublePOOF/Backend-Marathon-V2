from errors import Disposition
from queries import load

def report(db, r):
    reports = load("reports")
    if r["name"] not in reports:
        raise Disposition("MISSING")
    # All operational summaries are scoped to one lane.
    return {"rows": [dict(row) for row in db.execute(reports[r["name"]], {"lane":r["lane"]})]}
