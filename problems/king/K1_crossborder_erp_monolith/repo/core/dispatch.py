from . import accounts, bank_matching, dock, freight, lot_valuation, order_desk, origin_trace
from .clearance.workflow import dispatch as clearance
from .closeout.workflow import dispatch as closeout
from .recovery.workflow import dispatch as recovery
from .recount.workflow import dispatch as recount
from .handoff.workflow import dispatch as handoff
from .errors import DomainError
from .reporting import report
from . import settlement_history, scan_manifest, claim_workflow

from . import pool_archive, pool_quote, fund_book


POOL_FORMS = {
    "pool-quote": ({"tenant", "members", "cut"}, set()),
    "fund-note": ({"tenant", "fund", "notice", "base", "day", "entry"}, {"replaces"}),
    "fund-statement": ({"tenant", "fund", "through"}, {"known"}),
    "pool-close": ({"tenant", "fund", "file", "edition", "previous", "posting", "base", "day", "members", "cut"}, set()),
    "pool-copy": ({"tenant", "fund", "file", "edition"}, set()),
}


def check_pool_envelope(action, body):
    required, optional = POOL_FORMS[action]
    code = "fund_invalid" if action.startswith("fund-") else "pool_invalid"
    if not isinstance(body, dict) or not required <= body.keys() <= required | optional:
        raise DomainError(code, 422)
    if any(body[key] is None for key in optional if key in body):
        raise DomainError(code, 422)
    tenant = body["tenant"]
    if (not isinstance(tenant, str) or not 1 <= len(tenant) <= 80 or "\0" in tenant
            or any(0xd800 <= ord(char) <= 0xdfff for char in tenant)):
        raise DomainError(code, 422)


def joint_counter(db, engine, action, b):
    tenant = b["tenant"]
    if action == "pool-quote":
        return pool_quote.quote(db, engine, tenant, b["members"], b["cut"])
    if action == "fund-note":
        return fund_book.file_note(db, tenant, b["fund"], b["notice"], b["base"], b["day"], b["entry"],
                                   replaces=b.get("replaces"))
    if action == "fund-statement":
        return fund_book.statement(db, tenant, b["fund"], b["through"], b.get("known"))
    return pool_archive.handle(db, engine, action, b)


def dispatch(db, engine, action, b):
    if action == "health":
        return {"ready": True}
    if action in POOL_FORMS:
        check_pool_envelope(action, b)
    tenant = b["tenant"]
    writing = action in {"offline-segment", "offline-seal", "freight-file", "freight-withdraw", "sale", "refund", "open", "settle", "clearance-draft", "clearance-seal", "closeout-commit", "closeout-recovery-commit", "recount-stage", "recount-approve", "handoff-freeze", "handoff-ack"}
    writing = writing or action in bank_matching.WRITE_ACTIONS or action in {"lot-post", "origin-record", "origin-file"}
    writing = writing or action in {"recall-file", "recall-seal", "recall-apply", "recall-ack"}
    writing = writing or action in {"fund-note", "pool-close"}
    db.execute("BEGIN IMMEDIATE" if writing else "BEGIN")
    if action == "open":
        reply = accounts.create(db, b)
    else:
        revision = accounts.revision(db, tenant)
        if action in POOL_FORMS:
            reply = joint_counter(db, engine, action, b)
        elif action.startswith("recall-"):
            before = db.total_changes
            reply = claim_workflow.handle(db, engine, action, b)
            if action == "recall-ack" and db.total_changes > before:
                db.execute("UPDATE merchants SET revision=revision+1 WHERE tenant=?", (tenant,))
        elif action.startswith("bank-"):
            reply = bank_matching.handle(db, action, b)
        elif action.startswith("lot-"):
            reply = lot_valuation.handle(db, action, b)
        elif action.startswith("origin-"):
            reply = origin_trace.handle(db, action, b)
        elif action.startswith("freight-"):
            reply = freight.handle(db, engine, action, b, revision)
        elif action == "epoch":
            reply = {"revision": revision}
        elif action == "snapshot":
            reply = accounts.snapshot(db, tenant)
        elif action == "invoice":
            reply = accounts.invoice(db, tenant, b["order"])
        elif action == "offline-segment":
            reply = scan_manifest.publish(db, b)
        elif action == "offline-seal":
            reply = scan_manifest.seal(db, b)
        elif action == "report":
            if b["report"] in {"recall_reserve", "recall_postings"}:
                reply = claim_workflow.handle(db, engine, b["report"], b)
            elif b["report"] == "offline_reconciliation":
                reply = scan_manifest.report(db, b)
            elif b["report"] == "dock_asof":
                reply = settlement_history.report(db, b, revision)
            else:
                reply = report(db, b)
        elif action in {"clearance-draft", "clearance-seal", "clearance-view", "clearance-audit", "clearance-evidence"}:
            span = settlement_history.before_draft(db, b) if action == "clearance-draft" else None
            reply = clearance(db, engine, action, b, revision)
            if span is not None:
                settlement_history.file_period(db, tenant, b["packet"], span, revision)
        elif action in {"handoff-freeze", "handoff-ack", "handoff-view"}:
            reply = handoff(db, engine, action, b, revision)
        elif action in {"recount-stage", "recount-view", "recount-approve", "recount-audit"}:
            reply = recount(db, engine, action, b, revision)
        elif action in {"closeout-recovery-commit", "closeout-recovery-view"}:
            before = db.total_changes
            reply = recovery(db, engine, action, b, revision)
            if db.total_changes != before:
                db.execute("UPDATE merchants SET revision=revision+1 WHERE tenant=?", (tenant,))
        elif action in {"closeout-commit", "closeout-view"}:
            before = db.total_changes
            reply = closeout(db, engine, action, b, revision)
            if db.total_changes != before:
                db.execute("UPDATE merchants SET revision=revision+1 WHERE tenant=?", (tenant,))
        elif action in {"sale", "refund", "settle"}:
            operations = {"sale": order_desk.place, "refund": order_desk.credit}
            operation = operations.get(action) or (lambda db, engine, body: dock.settle(db, engine, body, revision))
            before = db.total_changes
            reply = operation(db, engine, b)
            if db.total_changes != before:
                db.execute("UPDATE merchants SET revision=revision+1 WHERE tenant=?", (tenant,))
        else:
            raise DomainError("unknown_operation", 404)
    db.commit()
    return reply
