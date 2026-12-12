from app.clock import event_time
from app.errors import StockError
from app.fields import text
from app.plans.codec import decode
from app.plans.contract import stage_station
from app.plans.journal import add
from app.plans.present import stage_state
from app.plans.store import require, set_result
from app.services.handover import close_sheet, snapshot


def execute_ready(db, row, now, station):
    request = decode(row["instructions"])
    request["expected_revision"] = snapshot(db, row["sku"])["revision"]
    result = close_sheet(db, request)
    saved = set_result(db, row, "applied", now, result)
    add(db, row["sequence"], now, station, "applied")
    return saved


def apply(db, body):
    row = require(db, text(body, "sku"), text(body, "sheet"))
    if row["state"] != "ready":
        if row["state"] == "applied":
            return stage_state(row)
        raise StockError(409, "Stage cannot be applied")
    return stage_state(execute_ready(db, row, event_time(body), stage_station(body)))
