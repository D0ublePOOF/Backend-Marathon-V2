from . import receipts
from .errors import DomainError
from .fulfilment import pick
from .reverse_logistics import put_away
from .values import amount, whole

def place(db, engine, b):
    tenant, doc = b["tenant"], b["order"]
    n, price, fx = whole(b["units"]), amount(b["unit_minor"]), amount(b["rate"], fractional=True)
    lane = b.get("lane", "standard")
    sig = receipts.fingerprint([n, price, fx, lane])
    previous = receipts.lookup(db, tenant, "sale", doc, sig)
    if previous is not None:
        return previous
    total, = engine.call("sale", price, n, fx)
    picks = pick(db, tenant, doc, n, lane)
    db.execute("INSERT INTO sales(tenant,doc,units,rate,unit_minor,lane,total) VALUES(?,?,?,?,?,?,?)",
               (tenant, doc, n, fx, price, lane, total))
    for seq, (warehouse, units) in enumerate(picks):
        db.execute("INSERT INTO dispatches(tenant,doc,seq,warehouse,units) VALUES(?,?,?,?,?)",
                   (tenant, doc, seq, warehouse, units))
    db.execute("INSERT INTO postings(tenant,doc,kind,amount) VALUES(?,?,?,?)", (tenant, doc, "sale", total))
    reply = {"order": doc, "amount": total, "dispatch": dict(picks)}
    receipts.remember(db, tenant, "sale", doc, sig, reply)
    return reply

def credit(db, engine, b):
    tenant, doc, ref = b["tenant"], b["order"], b["return_ref"]
    n = whole(b["units"])
    payout = None
    if "payout" in b:
        from .values import payout_terms, record_payout
        payout = payout_terms(b)
    scan = receipts.scan_terms(b) if "offline" in b else None
    if payout is None:
        parts = [doc, n]
    else:
        parts = [doc, n, payout["currency"], payout["rate"]]
    sig = receipts.fingerprint(parts)
    if scan is not None:
        previous = receipts.offline_receipt(db, tenant, scan, ref, sig)
    else:
        previous = receipts.lookup(db, tenant, "refund", ref, sig)
        if previous is not None and db.execute("SELECT 1 FROM offline_refund WHERE tenant=? AND ref=?",
                                               (tenant, ref)).fetchone():
            raise DomainError("document_conflict")
    if previous is not None:
        return previous
    order = db.execute("SELECT * FROM sales WHERE tenant=? AND doc=?", (tenant, doc)).fetchone()
    if not order:
        raise DomainError("unknown_order", 404)
    if order["returned"] + n > order["units"]:
        raise DomainError("quantity_exceeds_dispatch")
    credit, = engine.call("credit", order["total"], order["units"], order["returned"], n)
    put_away(db, tenant, doc, ref, n)
    db.execute("UPDATE sales SET returned=returned+? WHERE tenant=? AND doc=?", (n, tenant, doc))
    db.execute("INSERT INTO returns VALUES(?,?,?,?,?)", (tenant, ref, doc, n, credit))
    db.execute("INSERT INTO postings(tenant,doc,kind,amount) VALUES(?,?,?,?)", (tenant, doc, "refund", str(-int(credit))))
    reply = {"return_ref": ref, "order": doc, "credit": credit}
    if payout is not None:
        reply["payout"] = record_payout(db, engine, tenant, doc, credit, payout)
    if scan is not None:
        receipts.save_scan(db, tenant, scan, ref, sig)
    receipts.remember(db, tenant, "refund", ref, sig, reply)
    return reply
