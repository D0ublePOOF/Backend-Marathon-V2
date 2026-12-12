"""Return counter used by the afternoon shift."""
import json

from app.errors import StockError
from app.fields import text, units


def intake(db, body):
    sku, bag, kind = (text(body, key) for key in ("sku", "bag", "kind"))
    rows = body.get("rows", [])
    summary = {"received": 0, "good": 0, "hold": 0, "scrap": 0, "waiting": 0}
    if kind == "manifest":
        for row in rows:
            rid, carton = text(row, "shipment"), text(row, "carton")
            first, last = units(row, "first"), units(row, "last")
            sale = db.execute("SELECT qty FROM reservations WHERE reservation_id=?", (rid,)).fetchone()
            if sale is None or last > sale["qty"] or last < first:
                raise StockError(409, "Shipment incomplete")
            db.execute("INSERT OR REPLACE INTO dock_allocations VALUES(?,?,?,?,?,?)",
                       (sku, bag, carton, rid, first, last))
    elif kind in {"inspect", "release"}:
        if not rows:
            raise StockError(422, "Missing worksheet")
        for row in rows:
            qty = units(row, "last") - units(row, "first") + 1
            if row.get("grade") == "good":
                db.execute("UPDATE inventory SET available=available+?,sold=sold-? WHERE sku=? AND sold>=?",
                           (qty, qty, sku, qty))
    count = db.execute("SELECT COALESCE(SUM(last_piece-first_piece+1),0) FROM dock_allocations WHERE sku=? AND bag=?",
                       (sku, bag)).fetchone()[0]
    summary.update(received=count, waiting=count)
    return summary
