from errors import Disposition
from policy import ATTEMPT_LIMIT
from queries import load
from classroom.store import envelope
from receipt import delivery

Q = load("statements")

def plan(db, command):
    rows = db.execute(Q["expired_leases"], (command["lane"], command["group"], command["now"]))
    return {"entries": [dict(row) for row in rows]}

def apply_plan(db, command):
    changed = []
    for entry in command["entries"]:
        try:
            row = delivery(db, {**command, "key": entry["key"]})
        except Disposition as error:
            if str(error) != "MISSING":
                raise
            continue
        if envelope(db, row["seq"]) is not None:
            continue
        target = "dead" if entry["attempt"] >= ATTEMPT_LIMIT else "ready"
        observed = {"token": entry["token"], "generation": entry["generation"],
                    "attempt": entry["attempt"], "until": entry["until"], "now": command["now"]}
        cursor = db.execute(Q["expire_lease"], {**observed, "state": target,
                            "seq": row["seq"], "subscriber": command["group"]})
        if cursor.rowcount:
            changed.append(entry["key"])
    return {"changed": changed}
