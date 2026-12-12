import json
from errors import Disposition
from queries import load
Q = load("statements")

def delivery(db, r):
    row = db.execute(Q["delivery"], (r["lane"], r["key"], r["group"])).fetchone()
    if not row:
        raise Disposition("MISSING")
    return row

def inspect(db, r):
    row = delivery(db, r)
    return {"state":row["state"], "attempt":row["attempts"], "generation":row["generation"]}

def message(row, token, attempt, until):
    return {"key":row["key"], "topic":row["topic"], "body":json.loads(row["payload"]),
            "token":token, "until":until, "attempt":attempt}
