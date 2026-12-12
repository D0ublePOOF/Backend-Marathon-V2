from app.dock.allocation import size
from app.errors import StockError


def inspect(db, sku, bag, ticket, rows):
    good = 0
    for row in rows:
        carton, first, last, grade = (row[key] for key in ("carton", "first", "last", "grade"))
        parent = row.get("parent", "")
        if last > size(db, sku, bag, carton):
            raise StockError(409, "Piece numbers exceed the carton label")
        history = db.execute("""
            SELECT ticket, grade, parent, from_piece, to_piece FROM dock_decisions
            WHERE sku=? AND bag=? AND carton=? AND from_piece<=? AND to_piece>=?
        """, (sku, bag, carton, last, first)).fetchall()
        if not parent:
            if history:
                raise StockError(409, "Piece already inspected")
        else:
            cleared = any(prior["parent"] for prior in history)
            held = sum(min(last, prior["to_piece"]) - max(first, prior["from_piece"]) + 1
                       for prior in history if not prior["parent"] and prior["grade"] == "hold"
                       and prior["ticket"] == parent)
            if cleared or held != last - first + 1:
                raise StockError(409, "Original hold does not cover every uncleared piece")
        db.execute("INSERT INTO dock_decisions VALUES(?,?,?,?,?,?,?,?)",
                   (sku, bag, ticket, carton, first, last, grade, parent))
        if grade == "good":
            good += last - first + 1
    if good:
        credited = db.execute("""
            UPDATE inventory SET available=available+?, sold=sold-?, revision=revision+1
            WHERE sku=? AND sold>=?
        """, (good, good, sku, good)).rowcount
        if not credited:
            raise StockError(409, "The inventory cannot cover this credit")


def balance(db, sku, bag):
    received = db.execute("""
        SELECT sum(last_piece-first_piece+1) FROM dock_allocations WHERE sku=? AND bag=?
    """, (sku, bag)).fetchone()[0]
    if received is None:
        raise StockError(404, "Arrival manifest not filed")
    totals = dict(received=received, waiting=received, good=0, hold=0, scrap=0)
    for grade, parent, qty in db.execute("""
        SELECT grade, parent, sum(to_piece-from_piece+1) FROM dock_decisions
        WHERE sku=? AND bag=? GROUP BY grade,parent
    """, (sku, bag)):
        totals["hold" if parent else "waiting"] -= qty
        totals[grade] += qty
    return totals
