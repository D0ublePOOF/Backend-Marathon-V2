from .errors import DomainError
from .values import whole

def create(db, b):
    tenant, stocks = b["tenant"], b["stock"]
    if db.execute("SELECT 1 FROM merchants WHERE tenant=?", (tenant,)).fetchone():
        raise DomainError("already_open")
    if not isinstance(stocks, dict) or not stocks or not all(isinstance(k, str) and k for k in stocks):
        raise DomainError("bad_opening", 422)
    db.execute("INSERT INTO merchants VALUES(?,0)", (tenant,))
    for depot, count in stocks.items():
        count = whole(count, 0)
        db.execute("INSERT INTO bins VALUES(?,?,?)", (tenant, depot, count))
        db.execute("INSERT INTO moves(tenant,warehouse,ref,units,reason) VALUES(?,?,?,?,?)",
                   (tenant, depot, "opening", count, "receive"))
    return {"tenant": tenant}

def revision(db, tenant):
    row = db.execute("SELECT revision FROM merchants WHERE tenant=?", (tenant,)).fetchone()
    if not row:
        raise DomainError("unknown_tenant", 404)
    return row[0]

def snapshot(db, tenant):
    stock = dict(db.execute("SELECT warehouse,on_hand FROM bins WHERE tenant=?", (tenant,)))
    posts = db.execute("SELECT amount FROM postings WHERE tenant=?", (tenant,)).fetchall()
    return {"revision": revision(db, tenant), "stock": stock,
            "net": str(sum(int(row[0]) for row in posts)), "posting_count": len(posts)}

def invoice(db, tenant, doc):
    row = db.execute("SELECT doc AS 'order',units,returned,total AS amount,rate,lane FROM sales "
                     "WHERE tenant=? AND doc=?", (tenant, doc)).fetchone()
    if not row:
        raise DomainError("unknown_order", 404)
    return dict(row)
