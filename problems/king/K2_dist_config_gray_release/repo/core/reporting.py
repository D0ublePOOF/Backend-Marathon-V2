import json
from .database import ROOT
from .errors import DomainError

def report(db, body):
    catalog = ROOT / "catalog" / "reports"
    entries = {p.stem: p for p in catalog.glob("*.json")}
    name = body["report"]
    if name not in entries:
        raise DomainError("unknown_report", 404)
    spec = json.loads(entries[name].read_text(encoding="utf-8"))
    statement = (ROOT / "sql" / "reports" / (name + ".sql")).read_text(encoding="utf-8")
    rows = [dict(row) for row in db.execute(statement, (body["tenant"],))]
    return {"columns": spec["columns"], "rows": rows, "title": spec["title"]}
