from errors import Disposition
from policy import ATTEMPT_LIMIT, expired
from receipt import delivery
from queries import load
from classroom.store import envelope
Q = load("statements")

def acknowledge(db, r):
    row = delivery(db, r)
    if envelope(db, row["seq"]) is not None:
        raise Disposition("CLASSIFIED")
    matches = row["owner"] == r["owner"] and row["token"] == r["token"]
    if r["op"] == "ack" and row["state"] == "done" and matches:
        return {}
    if row["state"] != "leased" or not matches or expired(row["until_ms"], r["now"]):
        raise Disposition("STALE")
    if r["op"] == "ack":
        state = "done"
    else:
        state = "dead" if row["attempts"] >= ATTEMPT_LIMIT else "ready"
    db.execute(Q["finish"], (state, row["seq"], r["group"]))
    return {}
