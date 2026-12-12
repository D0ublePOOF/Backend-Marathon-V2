from sql_loader import queries

Q = queries("closing")


def snapshot(db):
    balances = [row for row in db.execute(Q["origin"]) if row["account"] != "@fees"]
    lines = [(r["account"], str(r["opening"]), str(r["balance"] - r["opening"]), str(r["balance"])) for r in balances]
    counts = db.execute(Q["counts"]).fetchone()
    return (str(sum(row["balance"] for row in balances)), "0", counts["posted"], counts["reversed"]), lines
