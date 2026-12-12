from errors import Disposition
from queries import load
from classroom.store import envelope
from receipt import delivery
Q = load("statements")

def redrive(db, r):
    row = delivery(db, r)
    if envelope(db, row["seq"]) is not None:
        raise Disposition("CLASSIFIED")
    if row["state"] != "dead":
        raise Disposition("STATE")
    db.execute(Q["revive"], (row["seq"], r["group"]))
    return {"generation":row["generation"] + 1}
