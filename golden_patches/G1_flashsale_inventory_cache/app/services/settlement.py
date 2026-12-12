from app.errors import StockError


def settle(db, rid, target, *, sku=None):
    row = db.execute("SELECT * FROM reservations WHERE reservation_id=?", (rid,)).fetchone()
    if sku is not None and (row is None or row["sku"] != sku):
        raise StockError(409, "Ticket is not assigned to this stock sheet")
    if row is None:
        raise StockError(404, "Unknown reservation")
    if row["status"] != "reserved":
        raise StockError(409, "Reservation already closed")

    if target not in {"confirmed", "cancelled", "expired"}:
        raise StockError(422, "Unknown settlement outcome")
    qty = row["qty"]
    returned, shipped = (0, qty) if target == "confirmed" else (qty, 0)
    stock = db.execute("""
        UPDATE inventory
        SET available=available+?, reserved=reserved-?, sold=sold+?, revision=revision+1
        WHERE sku=? AND reserved>=? AND available>=0 AND sold>=0
          AND total_stock=available+reserved+sold
        RETURNING revision
    """, (returned, qty, shipped, row["sku"], qty)).fetchone()
    if stock is None:
        raise StockError(409, "Stock needs reconciliation before this reservation can be closed")
    updated = db.execute("""
        UPDATE reservations SET status=? WHERE reservation_id=? AND status='reserved'
        RETURNING *
    """, (target, rid)).fetchone()
    if updated is None:
        raise StockError(409, "Reservation already closed")
    return dict(updated)
