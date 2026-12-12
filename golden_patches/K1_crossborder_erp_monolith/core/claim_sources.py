"""Evidence available to the recall desk from the three source books."""
import json

from .errors import DomainError
from .lot_layers import read_cards
from .origin_trace import last_known


def current_cut(db, tenant, form):
    cost, = db.execute("SELECT COALESCE(MAX(seq),0) FROM lot_event WHERE tenant=?", (tenant,)).fetchone()
    bank, = db.execute("SELECT COALESCE(MAX(generation),0) FROM bank_version "
                       "WHERE tenant=? AND statement=?", (tenant, form["statement"])).fetchone()
    return {"origin": last_known(db, tenant, form["book"]), "cost": cost, "bank": bank}


def purchase_terms(db, tenant, position, lines):
    rows = db.execute("SELECT seq,body FROM lot_event WHERE tenant=? AND seq<=? ORDER BY seq",
                      (tenant, position))
    events = ({**json.loads(body), "seq": seq} for seq, body in rows)
    cards = read_cards(events, as_of=position)
    terms = []
    for line in lines:
        ticket = line["ticket"]
        receipt = cards.moves.get(ticket)
        if receipt is None or receipt["kind"] != "receive":
            raise DomainError("recall_evidence")
        voucher = cards.voucher(ticket, position)
        quantity, amount = voucher["units"], int(voucher["minor"])
        if voucher["warehouse"] != line["lot"][0] or line["offset"] + line["units"] > quantity or amount < 0:
            raise DomainError("recall_evidence")
        terms.append((amount, quantity, line["offset"], line["units"]))
    return terms


def paid_faces(db, tenant, statement, generation):
    row = db.execute("SELECT s.faces,v.report FROM bank_statement s JOIN bank_version v "
                     "ON v.tenant=s.tenant AND v.statement=s.statement "
                     "WHERE s.tenant=? AND s.statement=? AND v.generation=?",
                     (tenant, statement, generation)).fetchone()
    if row is None:
        raise DomainError("recall_evidence")
    report = json.loads(row["report"])
    if report["flow"] != "in" or report["currency"] != "CNY":
        raise DomainError("recall_evidence")
    if not report["closed"]:
        return {}
    faces = json.loads(row["faces"])
    applied = {ref for entry in report["settlement"]["lines"] for ref in entry["applied"]}
    if not applied <= faces.keys():
        raise DomainError("recall_evidence")
    return {ref: int(faces[ref]) for ref in applied}
