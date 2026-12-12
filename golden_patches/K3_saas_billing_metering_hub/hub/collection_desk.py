import json
import collection_plan_store
import collection_payments
import invoice_store
from collection_statement import statement
from calendar_store import at
from collection_dates import installments
from collection_terms import label, positive, terms


def denied(code, status=409):
    return status, {"error": code}


def snapshot(db, t, spec):
    bill = invoice_store.find(db, t, spec["invoice"])
    if bill is None:
        return denied("collection_invoice", 404)
    if bill["voided"]:
        return denied("collection_void")
    source = at(db, t, spec["schedule"], int(spec["revision"]))
    if source is None:
        return denied("collection_calendar", 404)
    if spec["start"] < bill["period"]:
        return denied("collection_window")
    rows = installments(json.loads(source["definition"]), spec, int(bill["amount"]))
    if rows is None:
        return denied("collection_window")
    return 200, {k: spec[k] for k in ("invoice", "schedule", "revision", "start", "convention")} | {
        "principal": str(bill["amount"]),
        "installments": rows,
    }


def command(db, tenant, op, data):
    try:
        return dispatch(db, tenant, op, data)
    except (ValueError, TypeError, OverflowError):
        return denied("collection_packet", 422)


def dispatch(db, t, op, b):
    if op == "collection_preview":
        return snapshot(db, t, terms(b))
    key = label(b.get("plan"))
    plan = collection_plan_store.find(db, t, key)
    if op == "collection_issue":
        spec = terms(b)
        signature = json.dumps(spec, sort_keys=True, separators=(",", ":"))
        if plan:
            if plan["signature"] != signature:
                return denied("collection_conflict")
            return 200, json.loads(plan["receipt"])
        status, reply = snapshot(db, t, spec)
        if status != 200:
            return status, reply
        if collection_plan_store.for_invoice(db, t, spec["invoice"]):
            return denied("collection_assigned")
        receipt = dict(reply, plan=key)
        collection_plan_store.add(db, t, key, spec["invoice"], signature, receipt)
        return 201, receipt
    if not plan:
        return denied("collection_plan", 404)
    if op == "collection_show":
        return 200, json.loads(plan["receipt"])
    if op == "collection_statement":
        return 200, statement(db, t, plan)
    reference = label(b.get("payment"))
    previous = collection_payments.find(db, t, reference)
    if previous and previous["plan"] != key:
        return denied("collection_payment_conflict")
    if op == "collection_reverse":
        if not previous:
            return denied("collection_payment", 404)
        collection_payments.reverse(db, t, reference)
        return 200, dict(plan=key, payment=reference, minor=previous["minor"], reversed=True)
    amount = positive(b.get("minor"), 30)
    if previous:
        if previous["minor"] != amount:
            return denied("collection_payment_conflict")
        return 200, json.loads(previous["receipt"])
    if invoice_store.find(db, t, plan["invoice"])["voided"]:
        return denied("collection_void")
    before = int(statement(db, t, plan)["outstanding"])
    if int(amount) > before:
        return denied("collection_overpaid")
    receipt = dict(plan=key, payment=reference, minor=amount, outstanding=str(before - int(amount)))
    collection_payments.add(db, t, reference, key, amount, receipt)
    return 201, receipt
