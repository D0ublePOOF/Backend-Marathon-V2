from errors import Rejected
from sql_loader import queries

SQL = queries("turnover_sql")


def turnover(db, command):
    batch, account = command["batch"], command["account"]
    closing = db.execute("SELECT state, revision FROM closing_job WHERE batch=?", (batch,)).fetchone()
    if closing is None:
        raise Rejected("MISSING")
    if closing["state"] != "published":
        raise Rejected(closing["state"].upper())
    statement = db.execute(SQL["account"], (batch, account)).fetchone()
    if statement is None:
        raise Rejected("MISSING")

    balance = int(statement["opening"])
    credit = debit = 0
    matches = []
    more = False
    for row in db.execute(SQL["entries"], (account, closing["revision"])):
        delta = row["delta"]
        balance += delta
        credit += max(delta, 0)
        debit += max(-delta, 0)
        if row["revision"] <= int(command["after"]):
            continue
        if command["direction"] == "in" and delta <= 0 or command["direction"] == "out" and delta >= 0:
            continue
        if len(matches) == command["limit"]:
            more = True
            continue
        matches.append({"revision": str(row["revision"]), "ref": row["ref"], "kind":row["kind"],
                        "delta":str(delta), "running":str(balance)})
    return {"batch":batch,"account":account,"revision":str(closing["revision"]),"opening":statement["opening"],
            "closing":str(balance), "debit":str(debit), "credit":str(credit),
            "entries":matches, "next":matches[-1]["revision"] if more else None}
