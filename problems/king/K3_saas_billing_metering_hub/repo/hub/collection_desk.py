import json
import collection_plan_store
import collection_payments
import invoice_store
from collection_statement import statement
from calendar_store import latest
from collection_dates import installments
from collection_terms import label, positive, terms


def command(db, t, op, b):
    key = label(b.get("plan"))
    plan = collection_plan_store.find(db, t, key)
    if op in ("collection_preview", "collection_issue"):
        info = terms(b)
        bill = invoice_store.find(db, t, info["invoice"])
        calendar = latest(db, t, info["schedule"])
        if not bill or not calendar:
            return 404, {"error": "invoice"}
        definition = json.loads(calendar["definition"])
        info["revision"] = str(calendar["revision"])
        reply = {k: info[k] for k in ("schedule", "invoice", "revision", "start", "convention")}
        reply["principal"] = str(bill["amount"])
        try:
            reply["installments"] = installments(definition, info, bill["amount"])
        except (ValueError, TypeError, OverflowError):
            return 422, {"error": "term"}
        if op == "collection_preview":
            return 200, reply
        receipt = dict(reply, plan=key)
        collection_plan_store.add(db, t, key, info["invoice"], key, receipt)
        return 201, receipt
    if not plan:
        return 404, {"error": "invoice"}
    if op == "collection_show":
        return 200, json.loads(plan["receipt"])
    state = statement(db, t, plan)
    if op == "collection_statement":
        return 200, state
    outstanding = int(state["outstanding"])
    ref = label(b.get("payment"))
    if op == "collection_reverse":
        collection_payments.reverse(db, t, ref)
        return 200, {"payment": ref}
    amount = positive(b.get("minor"), 30)
    result = dict(plan=key, payment=ref, minor=amount, outstanding=str(outstanding - int(amount)))
    collection_payments.add(db, t, ref, key, amount, result)
    return 201, result
