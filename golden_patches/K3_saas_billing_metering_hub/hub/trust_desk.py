import json
import invoice_store
from trust_journal import accepted, encode, events, issued, source
from trust_statements import bridge, view
from trust_terms import Refusal, read_intent, read_terms, word


def open_book(db, tenant, book, body):
    request = read_terms(body)
    old = db.execute("SELECT terms FROM trust_book WHERE tenant=? AND book=?", (tenant,book)).fetchone()
    if old:
        terms = json.loads(old[0])
        if [{k:v for k,v in row.items() if k != "original"} for row in terms] != request:
            raise Refusal("trust_conflict")
        return 200, dict(book=book, lines=terms)
    terms = []
    for row in request:
        key = row["invoice"]
        invoice = invoice_store.find(db, tenant, key)
        if invoice is None or invoice["voided"]:
            raise Refusal("trust_invoice")
        if db.execute("SELECT 1 FROM trust_pledge WHERE tenant=? AND invoice=?", (tenant,key)).fetchone():
            raise Refusal("trust_pledged")
        terms.append(dict(row, original=str(invoice["amount"])))
    db.execute("INSERT INTO trust_book VALUES(?,?,?)", (tenant,book,encode(terms)))
    db.executemany("INSERT INTO trust_pledge VALUES(?,?,?)", [(tenant,row["invoice"],book) for row in terms])
    return 201, dict(book=book, lines=terms)


def command(db, tenant, op, body):
    try:
        book = word(body.get("book"))
        if op == "trust_open":
            return open_book(db, tenant, book, body)
        if op in {"trust_post", "trust_return"}:
            return accepted(db, tenant, book, read_intent(op[6:], body))
        terms = source(db, tenant, book)
        if op == "trust_copy":
            ticket = word(body.get("ticket"))
            row = issued(db, tenant, book, ticket)
            if row is None:
                raise Refusal("trust_ticket", 404)
            return 200, json.loads(row["receipt"])
        history = events(db, tenant, book)
        if op == "trust_view":
            return 200, view(book, terms, history, body)
        if op == "trust_bridge":
            return 200, bridge(book, terms, history, body)
        return 404, {"error":"operation"}
    except Refusal as error:
        return error.status, {"error": error.code}
