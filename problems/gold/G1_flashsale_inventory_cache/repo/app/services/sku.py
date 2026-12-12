from app.errors import StockError
from app.fields import text, units


def register(db, body):
    sku = text(body, "sku")
    total = units(body, "total_stock", minimum=0)
    if db.execute("SELECT 1 FROM inventory WHERE sku=?", (sku,)).fetchone():
        raise StockError(409, "SKU already registered")
    db.execute("INSERT INTO inventory(sku,total_stock,available) VALUES(?,?,?)", (sku, total, total))
    return dict(db.execute("SELECT * FROM inventory WHERE sku=?", (sku,)).fetchone())
