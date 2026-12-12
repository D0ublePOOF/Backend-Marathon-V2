from app.clock import event_time
from app.errors import StockError
from app.fields import text, units
from app.plans.apply import execute_ready
from app.plans.present import stage_state
from app.plans.store import ready, transition


def _classify(db, row, now):
    db.execute("SAVEPOINT recover_stage")
    try:
        current = execute_ready(db, row, now, "sweeper")
    except StockError as exc:
        db.execute("ROLLBACK TO SAVEPOINT recover_stage")
        if exc.status not in {404, 409, 422}:
            raise
        current = transition(db, row, now, "sweeper", "blocked", {"detail": str(exc)})
    finally:
        db.execute("RELEASE SAVEPOINT recover_stage")
    return current


def recover(db, body):
    sku, now = text(body, "sku"), event_time(body)
    limit = units(body, "limit", default=8)
    if limit > 16:
        raise StockError(422, "Recovery scans at most 16 staged handovers")
    awaiting = ready(db, sku, limit, now)
    return {"plans": [stage_state(_classify(db, row, now)) for row in awaiting]}
