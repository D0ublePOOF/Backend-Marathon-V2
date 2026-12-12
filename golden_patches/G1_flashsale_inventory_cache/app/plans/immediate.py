from app.errors import StockError
from app.fields import text
from app.plans.apply import apply
from app.plans.codec import encode
from app.plans.contract import stage_request, stage_station
from app.plans.store import find
from app.services.handover import close_sheet


def deliver(db, body):
    sku, sheet = text(body, "sku"), text(body, "sheet")
    pending = find(db, sku, sheet)
    if pending is None:
        return close_sheet(db, body)

    # 即时过账和延迟交班共享同一个回执和单据范围。
    immediate = {key: value for key, value in body.items() if key != "expires_at"}
    instructions, now, _ = stage_request(immediate)
    if pending["instructions"] != encode(instructions):
        raise StockError(409, "Immediate handover does not match the staged instructions")
    command = {"sku": sku, "sheet": sheet, "station": stage_station(body), "now": now}
    result = apply(db, command)
    return result["confirmation"]
