import json

from trust_shares import apply_payment, unwind
from trust_terms import Refusal


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def source(db, tenant, book):
    row = db.execute("SELECT terms FROM trust_book WHERE tenant=? AND book=?", (tenant, book)).fetchone()
    if row is None:
        raise Refusal("trust_book", 404)
    return json.loads(row[0])


def events(db, tenant, book):
    return [(row["serial"], json.loads(row["intent"])) for row in db.execute(
        "SELECT serial,intent FROM trust_events WHERE tenant=? AND book=? ORDER BY serial", (tenant,book))]


def issued(db, tenant, book, ticket):
    return db.execute("SELECT intent,receipt FROM trust_events WHERE tenant=? AND book=? AND ticket=?",
                      (tenant, book, ticket)).fetchone()


def calculate(terms, history, *, candidate=None):
    due = {r["invoice"]: int(r["original"]) for r in terms}
    remaining = {}
    entries = {}
    for serial, item in sorted(history, key=lambda pair: (pair[1]["day"], pair[0])):
        try:
            if item["kind"] == "post":
                applied = apply_payment(item, terms, due)
                remaining[item["ticket"]] = dict(applied)
            else:
                applied = unwind(item, terms, remaining.get(item["parent"]))
        except Refusal:
            if candidate is not None and serial != candidate:
                raise Refusal("trust_history")
            raise
        for invoice, change in applied.items():
            due[invoice] -= change
        entries[serial] = [{"invoice": r["invoice"], "minor": str(applied[r["invoice"]])}
                           for r in terms if r["invoice"] in applied]
    return due, entries


def accepted(db, tenant, book, item):
    old = issued(db, tenant, book, item["ticket"])
    if old:
        if json.loads(old["intent"]) != item:
            raise Refusal("trust_conflict")
        return 200, json.loads(old["receipt"])
    terms = source(db, tenant, book)
    history = events(db, tenant, book)
    serial = history[-1][0] + 1 if history else 1
    _, entries = calculate(terms, history + [(serial,item)], candidate=serial)
    receipt = dict(book=book, ticket=item["ticket"], day=item["day"], serial=serial,
                   allocation=entries[serial])
    db.execute("INSERT INTO trust_events VALUES(?,?,?,?,?,?)",
               (tenant, book, serial, item["ticket"], encode(item), encode(receipt)))
    return 201, receipt
