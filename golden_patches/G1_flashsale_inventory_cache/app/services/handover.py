from app.clock import event_time
from app.errors import StockError
from app.fields import text
from app.services.handover_log import lookup, record
from app.services.settlement import settle
from app.services.sweeper import expire_stock

TARGETS = {"confirm": "confirmed", "cancel": "cancelled"}


def snapshot(db, sku):
    stock = db.execute(
        "SELECT revision, available, reserved, sold FROM inventory WHERE sku=?", (sku,)
    ).fetchone()
    if stock is None:
        raise StockError(404, "Unknown SKU")
    return dict(stock)


def parse_instructions(body):
    revision = body.get("expected_revision")
    if type(revision) is not int or revision < 1:
        raise StockError(422, "Invalid expected revision")
    cutoff = event_time({"now": body["cutoff"]}) if "cutoff" in body else None
    commands = body.get("items")
    if not isinstance(commands, list) or not 1 <= len(commands) <= 64:
        raise StockError(422, "Invalid number of handover lines")
    items = []
    seen = set()
    for command in commands:
        if not isinstance(command, dict):
            raise StockError(422, "Invalid handover line")
        identifier = text(command, "reservation_id")
        action = text(command, "action")
        if action not in TARGETS:
            raise StockError(422, "Unknown handover action")
        if identifier in seen:
            raise StockError(422, "Duplicate handover line")
        seen.add(identifier)
        items.append({"reservation_id": identifier, "action": action})
    return {"revision": revision, "cutoff": cutoff, "items": items}


def close_sheet(db, body):
    sku = text(body, "sku")
    sheet = text(body, "sheet")
    instructions = parse_instructions(body)
    before = snapshot(db, sku)
    saved = lookup(db, sku, sheet, instructions)
    if saved is not None:
        return saved
    if instructions["revision"] != before["revision"]:
        raise StockError(409, "Stock changed after the handover was prepared")

    completed = []
    for command in instructions["items"]:
        identifier = command["reservation_id"]
        outcome = TARGETS[command["action"]]
        row = settle(db, identifier, outcome, sku=sku)
        completed.append({"reservation_id": identifier, "status": row["status"]})
    cutoff = instructions["cutoff"]
    recovered = expire_stock(db, cutoff, sku=sku) if cutoff is not None else []
    confirmation = {"sku": sku, "sheet": sheet, "items": completed, "recovered": recovered,
                    "balance": snapshot(db, sku)}
    record(db, sku, sheet, instructions, confirmation)
    return confirmation
