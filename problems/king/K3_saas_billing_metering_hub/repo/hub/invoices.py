import invoice_store
import posting_store
from summary import summary


def issue(db, data):
    tenant, period, ident = data["tenant"], data["period"], data["id"]
    old = invoice_store.find(db, tenant, ident)
    if old:
        if old["period"] != period or old["voided"]:
            return 409, {"error": "invoice_conflict"}
        return 200, {"id": ident, "cents": old["amount"]}
    cycle = summary(db, tenant, period)
    if cycle["plan"] is None:
        return 409, {"error": "empty_period"}
    if invoice_store.active_in_period(db, tenant, period):
        return 409, {"error": "already_invoiced"}
    cents = cycle["cents"]
    invoice_store.create(db, tenant, ident, period, cents)
    posting_store.append(db, tenant, ident, "issue", cents)
    return 201, {"id": ident, "cents": cents}


def cancel(db, data, active_plan):
    tenant, ident = data["tenant"], data["id"]
    row = invoice_store.find(db, tenant, ident)
    if row is None:
        return 404, {"error": "invoice"}
    if row["voided"]:
        return 200, {"id": ident, "voided": True}
    invoice_store.mark_void(db, tenant, ident)
    from pricing import price
    usage = summary(db, tenant, row["period"])
    amount = price(active_plan, usage["units"] - usage["covered"])
    posting_store.append(db, tenant, ident, "void", -amount)
    return 200, {"id": ident, "voided": True}
