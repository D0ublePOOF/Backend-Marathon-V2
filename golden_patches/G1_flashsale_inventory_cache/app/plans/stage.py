from app.errors import StockError
from app.plans.codec import encode
from app.plans.contract import stage_request, stage_station
from app.plans.journal import add
from app.plans.present import stage_state
from app.plans.store import create, find, transition
from app.services.handover import parse_instructions, snapshot
from app.services.handover_log import lookup


def stage(db, body):
    instructions, now, expires = stage_request(body)
    station = stage_station(body)
    row = find(db, instructions["sku"], instructions["sheet"])
    if row is not None:
        if row["instructions"] != encode(instructions) or row["deadline"] != expires:
            raise StockError(409, "Sheet already records a different plan")
        return stage_state(row)
    validated = parse_instructions(instructions)
    prior = lookup(db, instructions["sku"], instructions["sheet"], validated)
    if prior is None:
        stock = snapshot(db, instructions["sku"])
        if stock["revision"] != instructions["expected_revision"]:
            raise StockError(409, "Stock changed before this plan was staged")
    row = create(db, instructions, station, now, expires)
    add(db, row["sequence"], now, station, "staged", {"revision": row["proposed_revision"]})
    if prior is not None:
        row = transition(db, row, now, station, "applied", prior)
    return stage_state(row)
