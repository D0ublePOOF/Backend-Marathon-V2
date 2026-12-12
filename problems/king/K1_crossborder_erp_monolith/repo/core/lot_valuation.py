"""Value incoming lots and apply sales returns against the source issue voucher."""

import json
import re

from .errors import DomainError
from .lot_layers import read_cards


FORMS = {
    "receive": {"warehouse", "units", "minor"},
    "issue": {"warehouse", "order", "units", "estimate"},
    "return": {"issue", "return_ref", "units"},
    "reprice": {"receipt", "minor"},
    "void": {"correction"},
    "close": set(),
}


def form_error():
    raise DomainError("lot_form", 422)


def reference(value):
    if not isinstance(value, str) or not value.strip():
        form_error()
    try:
        if len(value.encode("utf-8")) > 128:
            form_error()
    except UnicodeEncodeError:
        form_error()


def post_body(body):
    kind = body.get("kind")
    if not isinstance(kind, str) or kind not in FORMS or set(body) != {"ticket", "month", "kind"} | FORMS[kind]:
        form_error()
    for name in {"ticket", "warehouse", "order", "return_ref", "issue", "receipt", "correction"} & body.keys():
        reference(body[name])
    month = body["month"]
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) or month.startswith("0000"):
        form_error()
    if "units" in body and (type(body["units"]) is not int or not 1 <= body["units"] <= 1_000_000):
        form_error()
    for name in {"minor", "estimate"} & body.keys():
        if not isinstance(body[name], str) or not re.fullmatch(r"0|[1-9][0-9]{0,29}", body[name]):
            form_error()


def has_warehouse(db, tenant, warehouse):
    if not db.execute("SELECT 1 FROM bins WHERE tenant=? AND warehouse=?", (tenant, warehouse)).fetchone():
        raise DomainError("lot_source", 404)


def source(by_ticket, ticket, kind):
    event = by_ticket.get(ticket)
    if event is None or event["kind"] != kind:
        raise DomainError("lot_source", 404)
    return event


def dispatch_allowance(db, tenant, body, events):
    order, wh = body["order"], body["warehouse"]
    if not db.execute("SELECT 1 FROM sales WHERE tenant=? AND doc=?", (tenant, order)).fetchone():
        raise DomainError("lot_source", 404)
    physical, = db.execute("SELECT coalesce(sum(units),0) FROM dispatches WHERE tenant=? AND doc=? AND warehouse=?",
                           (tenant, order, wh)).fetchone()
    claimed = sum(e["units"] for e in events if e["kind"] == "issue" and e["order"] == order and e["warehouse"] == wh)
    if body["units"] + claimed > physical:
        raise DomainError("lot_quantity")


def return_allowance(db, tenant, body, events, by_ticket):
    issue = source(by_ticket, body["issue"], "issue")
    ref, wh = body["return_ref"], issue["warehouse"]
    returned = db.execute("SELECT doc,units FROM returns WHERE tenant=? AND ref=?", (tenant, ref)).fetchone()
    if returned is None:
        raise DomainError("lot_source", 404)
    if returned["doc"] != issue["order"]:
        raise DomainError("lot_link")
    physical, = db.execute("SELECT coalesce(sum(units),0) FROM moves "
                           "WHERE tenant=? AND ref=? AND reason='return' AND warehouse=?",
                           (tenant, ref, wh)).fetchone()
    applications = [e for e in events if e["kind"] == "return"]
    against_issue = sum(e["units"] for e in applications if e["issue"] == body["issue"])
    against_rma = sum(e["units"] for e in applications
                      if e["return_ref"] == ref and by_ticket[e["issue"]]["warehouse"] == wh)
    if body["units"] > min(issue["units"] - against_issue, physical - against_rma):
        raise DomainError("lot_quantity")


def post(db, tenant, body, events):
    by_ticket = {e["ticket"]: e for e in events}
    ticket, kind = body["ticket"], body["kind"]
    prior = by_ticket.get(ticket)
    if prior is not None:
        if body != {k: v for k, v in prior.items() if k != "seq"}:
            raise DomainError("lot_conflict")
        return {"ticket": ticket, "seq": prior["seq"]}
    closed = next((e["month"] for e in reversed(events) if e["kind"] == "close"), None)
    if closed is not None and body["month"] <= closed:
        raise DomainError("lot_closed")
    if kind in {"receive", "issue"}:
        has_warehouse(db, tenant, body["warehouse"])
    if kind == "issue":
        dispatch_allowance(db, tenant, body, events)
    elif kind == "return":
        return_allowance(db, tenant, body, events, by_ticket)
    elif kind == "reprice":
        source(by_ticket, body["receipt"], "receive")
    elif kind == "void":
        source(by_ticket, body["correction"], "reprice")
        if any(e["kind"] == "void" and e["correction"] == body["correction"] for e in events):
            raise DomainError("lot_void")
    seq = len(events) + 1
    db.execute("INSERT INTO lot_event (tenant,seq,ticket,body) VALUES (?,?,?,?)",
               (tenant, seq, ticket, json.dumps(body, ensure_ascii=False, separators=(",", ":"))))
    return {"ticket": ticket, "seq": seq}


def handle(db, action, packet):
    tenant = packet["tenant"]
    body = {k: v for k, v in packet.items() if k != "tenant"}
    if action == "lot-post":
        post_body(body)
    else:
        field = "warehouse" if action == "lot-book" else "ticket"
        if set(body) not in ({field}, {field, "as_of"}):
            form_error()
        reference(body[field])
        if "as_of" in body and (type(body["as_of"]) is not int or not 0 <= body["as_of"] <= 2**53 - 1):
            form_error()
    events = [{**json.loads(row["body"]), "seq": row["seq"]} for row in db.execute(
        "SELECT seq,body FROM lot_event WHERE tenant=? ORDER BY seq", (tenant,))]
    if action == "lot-post":
        return post(db, tenant, body, events)
    as_of = body.get("as_of", len(events))
    if as_of > len(events):
        raise DomainError("lot_cut")
    if action == "lot-book":
        has_warehouse(db, tenant, body["warehouse"])
        return read_cards(events, as_of=as_of, journal=True).balance(body["warehouse"], as_of)
    event = next((e for e in events[:as_of] if e["ticket"] == body["ticket"]), None)
    if event is None or event["kind"] not in {"receive", "issue", "return"}:
        raise DomainError("lot_source", 404)
    return read_cards(events, as_of=as_of).voucher(body["ticket"], as_of)
