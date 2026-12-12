import json
from . import eventlog
from .params import scope


def audit(db, command):
    count = command["count"]
    records = list(eventlog.page(db, scope(command), command["after"], count + 1, command["key"]))
    page = [{"event": row["event"], "key": row["key"], "generation": row["generation"],
             "attempt": row["attempt"], "kind": row["kind"], "worker": row["actor"],
             "now": row["at"], "detail": json.loads(row["detail"])} for row in records[:count]]
    return {"rows": page, "next": page[-1]["event"] if len(records) > count else None}
