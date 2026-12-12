from app.errors import StockError


def settle(db, rid, target, *, sku=None):
    row = db.execute("SELECT * FROM reservations WHERE reservation_id=?", (rid,)).fetchone()
    if row is None:
        raise StockError(404, "Unknown reservation")
    if row["status"] == "confirmed" or (target == "confirmed" and row["status"] != "reserved"):
        raise StockError(409, "Reservation already closed")

    qty = row["qty"]
    returned, shipped = (0, qty) if target == "confirmed" else (qty, 0)
    db.execute("UPDATE inventory SET available=available+?, reserved=reserved-?, sold=sold+?, revision=revision+1 WHERE sku=?",
               (returned, qty, shipped, row["sku"]))
    db.execute("UPDATE reservations SET status=? WHERE reservation_id=?", (target, rid))
    return dict(row) | {"status": target}
