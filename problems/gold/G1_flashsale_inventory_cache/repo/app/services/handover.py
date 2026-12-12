from app.errors import StockError
from app.fields import text
from app.services.handover_log import lookup, record
from app.services.settlement import settle
from app.services.sweeper import expire

TARGETS = {"confirm": "confirmed", "cancel": "cancelled"}


def snapshot(db, sku):
    stock = db.execute(
        "SELECT revision, available, reserved, sold FROM inventory WHERE sku=?", (sku,)
    ).fetchone()
    if stock is None:
        raise StockError(404, "Unknown SKU")
    return dict(stock)


def close_sheet(db, body):
    sku = text(body, "sku")
    sheet = text(body, "sheet")
    commands = body.get("items")
    if not isinstance(commands, list) or not commands:
        raise StockError(422, "A handover needs at least one line")
    completed = []
    if lookup(db, sku, sheet) is None:
        for command in commands:
            if not isinstance(command, dict):
                raise StockError(422, "Invalid handover line")
            identifier = text(command, "reservation_id")
            outcome = TARGETS.get(text(command, "action"))
            if not outcome:
                raise StockError(422, "Unknown handover action")
            try:
                row = settle(db, identifier, outcome)
            except StockError:
                continue
            completed.append({"reservation_id": identifier, "status": row["status"]})
        recovered = expire(db, {"now": body["cutoff"]})["expired_ids"] if "cutoff" in body else []
        answer = {"sku": sku, "sheet": sheet, "items": completed, "recovered": recovered,
                  "balance": snapshot(db, sku)}
        record(db, sku, sheet, commands, answer)
        return answer
    return {"sku": sku, "sheet": sheet, "items": completed, "recovered": [], "balance": snapshot(db, sku)}
