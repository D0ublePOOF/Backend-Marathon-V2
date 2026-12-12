import json

from ..errors import DomainError


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def original(db, tenant, book):
    return db.execute("SELECT packet,selected,capacity FROM watch_original WHERE tenant=? AND book=?",
                      (tenant, book)).fetchone()


def edition(db, tenant, book, number=None):
    if number is None:
        row = db.execute("SELECT sheet FROM watch_edition WHERE tenant=? AND book=? ORDER BY edition DESC LIMIT 1",
                         (tenant, book)).fetchone()
    else:
        row = db.execute("SELECT sheet FROM watch_edition WHERE tenant=? AND book=? AND edition=?",
                         (tenant, book, number)).fetchone()
    if row is None:
        raise DomainError("watch_book", 404)
    return json.loads(row[0])


def record(db, tenant, sheet):
    db.execute("INSERT INTO watch_edition VALUES(?,?,?,?)",
               (tenant, sheet["book"], sheet["edition"], encode(sheet)))


def remember(db, tenant, book, packet, selected, capacity):
    db.execute("INSERT INTO watch_original VALUES(?,?,?,?,?)",
               (tenant, book, encode(packet), encode(selected), encode(capacity)))


def exchange_receipt(db, tenant, book, request):
    return db.execute("SELECT moves,sheet FROM watch_exchange WHERE tenant=? AND book=? AND request=?",
                      (tenant, book, request)).fetchone()
