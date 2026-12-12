from app.plans.contract import stage_request, stage_station
from app.plans.journal import add
from app.plans.present import stage_state
from app.plans.store import create, find
from app.services.handover import snapshot


def stage(db, body):
    instructions, now, expires = stage_request(body)
    station = stage_station(body)
    row = find(db, instructions["sku"], instructions["sheet"])
    if row is None:
        stock = snapshot(db, instructions["sku"])
        instructions["expected_revision"] = stock["revision"]
        row = create(db, instructions, station, now, expires)
        add(db, row["sequence"], now, station, "staged")
    return stage_state(row)
