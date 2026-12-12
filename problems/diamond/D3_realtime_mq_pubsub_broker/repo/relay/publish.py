from errors import Disposition
from queries import load
from subscriptions import revision
from classroom import identity, store
Q = load("statements")

def publish(db, r):
    lane, key = r["lane"], r["key"]
    present = db.execute(Q["envelope"], (lane, key)).fetchone()
    if present:
        if ((present["topic"], present["payload"]) != (r["topic"], r["wire"])
                or not identity.same_envelope(db, present["seq"], r)):
            raise Disposition("CONFLICT")
        return {"seq": present["seq"]}
    if r["epoch"] != revision(db, lane):
        raise Disposition("CATALOG_MOVED")
    seq = db.execute(Q["accept"], (lane, key, r["topic"], r["wire"])).lastrowid
    db.executemany(Q["deliver"], [(seq, group) for group in r["targets"]])
    if "color" in r:
        store.attach(db, r, seq)
    return {"seq": seq}
