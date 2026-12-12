def put_away(db, tenant, order, ref, quantity):
    rows = db.execute("SELECT seq,warehouse,units,credited FROM dispatches "
                      "WHERE tenant=? AND doc=? ORDER BY seq DESC", (tenant, order)).fetchall()
    remaining = quantity
    for row in rows:
        count = min(remaining, row["units"] - row["credited"])
        if count:
            db.execute("UPDATE dispatches SET credited=credited+? WHERE tenant=? AND doc=? AND seq=?",
                       (count, tenant, order, row["seq"]))
            db.execute("UPDATE bins SET on_hand=on_hand+? WHERE tenant=? AND warehouse=?",
                       (count, tenant, row["warehouse"]))
            db.execute("INSERT INTO moves(tenant,warehouse,ref,units,reason) VALUES(?,?,?,?,?)",
                       (tenant, row["warehouse"], ref, count, "return"))
            remaining -= count
        if not remaining:
            break
