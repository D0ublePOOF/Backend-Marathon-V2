from app.clock import event_time
from app.errors import StockError
from app.fields import text
from app.plans.codec import decode
from app.plans.contract import stage_station
from app.plans.present import stage_state
from app.plans.store import require, transition
from app.services.handover import close_sheet


def execute_ready(db, row, now, station):
    if now < row["created_at"]:
        raise StockError(422, "Event time precedes the stage")
    if row["deadline"] is not None and now >= row["deadline"]:
        if station == "sweeper":
            return transition(db, row, now, station, "expired", None)
        raise StockError(410, "Stage has expired")
    instructions = decode(row["instructions"])
    result = close_sheet(db, instructions)
    return transition(db, row, now, station, "applied", result)


def apply(db, body):
    row = require(db, text(body, "sku"), text(body, "sheet"))
    if row["state"] == "applied":
        return stage_state(row)
    if row["state"] == "expired":
        raise StockError(410, "Stage has expired")
    if row["state"] != "ready":
        raise StockError(409, "Stage cannot be applied")
    return stage_state(execute_ready(db, row, event_time(body), stage_station(body)))
