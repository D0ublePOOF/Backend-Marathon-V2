def append(db, tenant, invoice, kind, cents):
    db.execute("INSERT INTO posting(tenant,invoice,kind,cents) VALUES(?,?,?,?)",
               (tenant, invoice, kind, cents))


def book(db, tenant):
    rows = db.execute("SELECT invoice,kind,cents FROM posting WHERE tenant=? ORDER BY id", (tenant,))
    postings = [dict(row) for row in rows]
    return {"balance": sum(row["cents"] for row in postings), "postings": postings}
