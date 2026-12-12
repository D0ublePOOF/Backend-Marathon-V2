from app.errors import StockError


def previous(db, customer, receipt, sku, qty, ttl):
    row = db.execute("SELECT * FROM reservations WHERE user_id=? AND receipt=?",
                     (customer, receipt)).fetchone()
    if row is None:
        return None
    if row["sku"] != sku:
        raise StockError(409, "Receipt already assigned")
    return dict(row)
