"""A counter copy of the latest warehouse and treasury postings."""
import json

from .bank_matching import spent
from .errors import DomainError
from .lot_layers import read_cards
from .origin_trace import last_known


def current_cut(db, tenant, form):
    cost, = db.execute("SELECT coalesce(max(seq),0) FROM lot_event WHERE tenant=?", (tenant,)).fetchone()
    bank, = db.execute("SELECT coalesce(max(generation),0) FROM bank_version WHERE tenant=? AND statement=?",
                       (tenant, form["statement"])).fetchone()
    return {"origin": last_known(db, tenant, form["book"]), "cost": cost, "bank": bank}


def warehouse_cards(db, tenant):
    rows = db.execute("SELECT seq,body FROM lot_event WHERE tenant=? ORDER BY seq", (tenant,))
    entries = [{**json.loads(body), "seq": number} for number, body in rows]
    return read_cards(entries, as_of=entries[-1]["seq"] if entries else 0)


def charge_on_receipt(cards, line, cost_head):
    ticket = line["ticket"]
    entry = cards.moves.get(ticket)
    if entry is None or entry["kind"] != "receive":
        raise DomainError("recall_evidence")
    source = cards.voucher(ticket, cost_head)
    return source["minor"], source["units"]


def bank_credits(db, tenant, statement):
    row = db.execute("SELECT faces FROM bank_statement WHERE tenant=? AND statement=?",
                     (tenant, statement)).fetchone()
    if row is None:
        raise DomainError("recall_evidence")
    faces = json.loads(row["faces"])
    credits = spent(db, (tenant, "in", "CNY"), faces)
    return {voucher: int(faces[voucher]) for voucher in credits}
