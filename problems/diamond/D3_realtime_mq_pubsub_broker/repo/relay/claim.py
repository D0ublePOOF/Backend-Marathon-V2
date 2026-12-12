from queries import load
from policy import ATTEMPT_LIMIT, expired
from receipt import message
from token_id import issue
Q = load("statements")

def claim(db, r):
    # Skip held messages so a long lease cannot starve later deliveries.
    candidates = db.execute(Q["candidates"], (r["lane"], r["group"])).fetchall()
    for row in candidates:
        if row["state"] == "leased" and not expired(row["until_ms"], r["now"]):
            continue
        ident = row["seq"], r["group"]
        if row["attempts"] >= ATTEMPT_LIMIT:
            db.execute(Q["bury"], ident)
            continue
        attempt, until = row["attempts"] + 1, r["now"] + r["lease"]
        token = issue(row, attempt, r["owner"])
        db.execute(Q["take"], (r["owner"], token, until, attempt, *ident))
        return {"item": message(row, token, attempt, until)}
    return {"item": None}
