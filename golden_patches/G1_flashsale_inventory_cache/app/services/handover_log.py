import json

from app.errors import StockError


def lookup(db, sku, sheet, instructions):
    row = db.execute(
        "SELECT instructions, confirmation FROM handover_log WHERE sku=? AND sheet=?",
        (sku, sheet),
    ).fetchone()
    if row is None:
        return None
    saved = json.loads(row["instructions"])
    confirmation = json.loads(row["confirmation"])
    if isinstance(saved, list):
        # 早期账本只存了操作行，无法安全推定该单使用的库存版本和截止时间。
        # 仍然保留入账流水并封存单号，交由仓站审计处理。
        raise StockError(409, "Handover number belongs to an older archived receipt")
    if saved != instructions:
        raise StockError(409, "Handover number already has different instructions")
    if confirmation.get("sku") != sku or confirmation.get("sheet") != sheet:
        raise StockError(409, "Archived handover does not match the current sheet")
    return confirmation


def record(db, sku, sheet, instructions, confirmation):
    db.execute(
        "INSERT INTO handover_log(sku,sheet,instructions,confirmation) VALUES(?,?,?,?)",
        (sku, sheet, json.dumps(instructions), json.dumps(confirmation)),
    )
