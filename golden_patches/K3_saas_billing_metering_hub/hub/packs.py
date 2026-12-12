def cover(db, tenant, pack, instant, qty):
    if not pack:
        return 0
    row = db.execute("SELECT * FROM pack WHERE tenant=? AND id=?", (tenant, pack)).fetchone()
    if row is None or row["expires"] <= instant:
        return 0
    amount = min(qty, row["allowance"] - row["spent"])
    db.execute("UPDATE pack SET spent=spent+? WHERE tenant=? AND id=?", (amount, tenant, pack))
    return amount
