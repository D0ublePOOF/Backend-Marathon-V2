from app.errors import StockError


def receive(db, sku, bag, rows):
    for row in rows:
        shipment, carton = row["shipment"], row["carton"]
        first, last = row["first"], row["last"]
        original = db.execute("""
            SELECT sku, status, qty FROM reservations WHERE reservation_id=?
        """, (shipment,)).fetchone()
        if not original or original["sku"] != sku or original["status"] != "confirmed" or last > original["qty"]:
            raise StockError(409, "The outbound receipt cannot support this carton")
        duplicate = db.execute("""
            SELECT 1 FROM dock_allocations WHERE
            (sku=? AND bag=? AND carton=?) OR
            (shipment=? AND first_piece<=? AND last_piece>=?)
        """, (sku, bag, carton, shipment, last, first)).fetchone()
        if duplicate:
            raise StockError(409, "Duplicate carton or previously returned shipment pieces")
        db.execute("INSERT INTO dock_allocations VALUES(?,?,?,?,?,?)", (sku, bag, carton, shipment, first, last))


def size(db, sku, bag, carton):
    row = db.execute("""
        SELECT last_piece-first_piece+1 FROM dock_allocations WHERE sku=? AND bag=? AND carton=?
    """, (sku, bag, carton)).fetchone()
    if not row:
        raise StockError(409, "Carton not on this manifest")
    return row[0]
