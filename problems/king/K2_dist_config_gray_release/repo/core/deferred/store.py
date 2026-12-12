import json
from pathlib import Path

from core.errors import DomainError
from core.impact.store import wire

ROOT = Path(__file__).resolve().parents[2] / "sql" / "deferred"
STATEMENTS = {file.stem: file.read_text(encoding="utf-8") for file in ROOT.glob("*.sql")}


def query(db, name, tenant, **params):
    return db.execute(STATEMENTS[name], {"tenant": tenant, **params})


def schedule(db, tenant, request, *, required=True):
    row = query(db, "read", tenant, request=request).fetchone()
    if row is None and required:
        raise DomainError("unknown_schedule", 404)
    return row


def log(db, tenant, request, event, observed=None, **details):
    query(db, "event", tenant, request=request, type=event, observed=observed, data=wire(details))


def view(db, tenant, request):
    row = schedule(db, tenant, request)
    history = query(db, "history", tenant, request=request)
    return {"request": request, "review": row["review"], "stamp": row["stamp"],
            "due": str(row["due"]), "state": row["state"], "epoch": row["lease_epoch"],
            "owner": row["owner"], "deadline": digit_string(row["deadline"]), "lease": row["lease"],
            "plan": json.loads(row["plan"]) if row["plan"] else None,
            "events": [{"revision": entry["revision"], "type": entry["type"],
                        "observed": digit_string(entry["observed"]), "data": json.loads(entry["data"])}
                       for entry in history]}


def digit_string(value):
    return str(value) if value is not None else None
