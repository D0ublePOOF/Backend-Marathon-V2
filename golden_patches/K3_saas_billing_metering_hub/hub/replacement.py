import invoice_store
from cycle_state import revision
from invoices import cancel, issue
from maintenance_tickets import lookup, save
from period_guard import matches


def reopen(db, data, account):
    tenant, ident = data["tenant"], data["id"]
    period, ticket, replacement = data["period"], data["ticket"], data["replacement"]
    operation = {"operation": "reopen", "period": period, "id": ident, "replacement": replacement}
    replay = lookup(db, tenant, ticket, operation)
    if replay is not None:
        return replay
    if not matches(db, tenant, period, data["expect"]):
        return 409, {"error": "review_stale"}
    original = invoice_store.find(db, tenant, ident)
    if original is None:
        return 404, {"error": "invoice"}
    if original["voided"] or original["period"] != period or ident == replacement:
        return 409, {"error": "invoice_conflict"}
    if invoice_store.find(db, tenant, replacement):
        return 409, {"error": "invoice_conflict"}
    db.execute("SAVEPOINT replacement")
    cancel(db, data, account["plan"])
    status, result = issue(db, {**data, "id": replacement})
    if status != 201:
        db.execute("ROLLBACK TO replacement")
        db.execute("RELEASE replacement")
        return status, result
    db.execute("RELEASE replacement")
    answer = {**result, "ticket": ticket, "revision": str(revision(db, tenant, period))}
    save(db, tenant, ticket, operation, answer)
    return 201, answer
