from app.clock import event_time
from app.fields import text, units
from app.plans.apply import execute_ready
from app.plans.present import stage_state
from app.plans.store import ready


def recover(db, body):
    sku, now = text(body, "sku"), event_time(body)
    limit = min(16, units(body, "limit", default=8))
    return {"plans": [stage_state(execute_ready(db, row, now, "sweeper")) for row in ready(db, sku, limit)]}
