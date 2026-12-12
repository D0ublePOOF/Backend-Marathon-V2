from accounts import apply_delta
from sql_loader import queries

Q = queries("statements")
def write_legs(db, ref, legs):
    for position, (account, delta) in enumerate(legs):
        if delta == 0:
            continue
        apply_delta(db, account, delta)
        db.execute(Q["append_leg"], (ref, position, account, delta))

def source_legs(db, ref):
    rows = db.execute(Q["legs"], (ref,)).fetchall()
    return [(r["account"], r["delta"]) for r in rows]
