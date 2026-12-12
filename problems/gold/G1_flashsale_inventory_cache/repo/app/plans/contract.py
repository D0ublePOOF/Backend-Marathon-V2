from app.clock import event_time
from app.errors import StockError
from app.fields import text


def stage_request(body):
    sku, sheet = text(body, "sku"), text(body, "sheet")
    now = event_time(body)
    expires = event_time({"now": body["expires_at"]}) if "expires_at" in body else None
    if expires is not None and expires <= now:
        raise StockError(422, "Stage expires before it can be executed")
    revision = body.get("expected_revision")
    if type(revision) is not int or not 1 <= revision <= 2**53 - 1:
        raise StockError(422, "Invalid expected revision")
    lines = body.get("items")
    if not isinstance(lines, list) or not 1 <= len(lines) <= 64:
        raise StockError(422, "Invalid number of stage lines")
    instructions = {"sku": sku, "sheet": sheet, "expected_revision": revision, "items": []}
    if "cutoff" in body:
        instructions["cutoff"] = event_time({"now": body["cutoff"]})
    for line in lines:
        if not isinstance(line, dict):
            raise StockError(422, "Invalid stage line")
        action = text(line, "action")
        if action not in {"confirm", "cancel"}:
            raise StockError(422, "Invalid stage action")
        instructions["items"].append({"reservation_id": text(line, "reservation_id"), "action": action})
    return instructions, now, expires


def stage_station(body):
    station = body.get("station", "web")
    if station not in {"web", "counter"}:
        raise StockError(422, "Invalid desk")
    return station
