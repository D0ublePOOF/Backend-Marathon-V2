from queries import load
Q = load("statements")

def revision(db, lane):
    row = db.execute(Q["epoch"], (lane,)).fetchone()
    return row[0] if row else 0

def subscribe(db, r):
    added = db.execute(Q["new_rule"], (r["lane"], r["group"], r["pattern"])).rowcount
    if added:
        db.execute(Q["tick"], (r["lane"],))
    return {"epoch": revision(db, r["lane"])}

def catalog(db, r):
    lane = r["lane"]
    rows = db.execute(Q["rules"], (lane,))
    return {"epoch": revision(db, lane), "rules": [{"group":row["subscriber"], "pattern":row["pattern"]} for row in rows]}
