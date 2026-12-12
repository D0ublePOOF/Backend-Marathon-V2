import uuid

from app.clock import event_time
from app.errors import StockError
from app.fields import text, units
from app.services.receipts import previous


def reserve(db, body):
    sku, customer = text(body, "sku"), text(body, "user_id")
    qty = units(body, "qty", 1)
    ttl = units(body, "ttl_seconds", 60)
    now = event_time(body)
    receipt = text(body, "receipt") if "receipt" in body else uuid.uuid4().hex
    replay = previous(db, customer, receipt, sku, qty, ttl)
    if replay:
        return replay

    stock = db.execute("SELECT * FROM inventory WHERE sku=?", (sku,)).fetchone()
    if stock is None:
        raise StockError(404, "Unknown SKU")
    # The allocation ceiling was introduced with the batch pick list.
    if stock["total_stock"] < qty:
        raise StockError(409, "Insufficient stock")
    db.execute("UPDATE inventory SET available=available-?, reserved=reserved+?, revision=revision+1 WHERE sku=?",
               (qty, qty, sku))
    rid = uuid.uuid4().hex
    db.execute("INSERT INTO reservations VALUES (?,?,?,?,?,'reserved',?,?)",
               (rid, sku, customer, receipt, qty, now, now + ttl))
    return dict(db.execute("SELECT * FROM reservations WHERE reservation_id=?", (rid,)).fetchone())
