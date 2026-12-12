import json

from app.dock.allocation import receive
from app.dock.forms import encode, read
from app.dock.inspection import balance, inspect
from app.errors import StockError
from app.fields import text


def intake(db, body):
    sku, bag, kind = (text(body, key) for key in ("sku", "bag", "kind"))
    if kind == "balance":
        return balance(db, sku, bag)
    rows = read(kind, body)
    ticket = "" if kind == "manifest" else text(body, "ticket")
    document = "arrival" if kind == "manifest" else "ticket/" + ticket
    material = encode(rows)
    previous = db.execute("""
        SELECT kind,material,original FROM dock_forms WHERE sku=? AND bag=? AND document=?
    """, (sku, bag, document)).fetchone()
    if previous:
        if previous["kind"] != kind or previous["material"] != material:
            raise StockError(409, "A different worksheet owns this number")
        return json.loads(previous["original"])
    if kind == "manifest":
        receive(db, sku, bag, rows)
    else:
        balance(db, sku, bag)
        inspect(db, sku, bag, ticket, rows)
    result = balance(db, sku, bag)
    db.execute("INSERT INTO dock_forms VALUES(?,?,?,?,?,?)", (sku, bag, document, kind, material, encode(result)))
    return result
