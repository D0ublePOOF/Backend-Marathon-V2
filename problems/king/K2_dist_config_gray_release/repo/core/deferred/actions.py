import json
from core.errors import DomainError
from core.impact import history, lifecycle
from core.impact.store import wire
from . import clock, patrol, receipts, reservation, store


def open_schedule(db, _engine, tenant, _head, body):
    request = body["request"]
    if store.schedule(db, tenant, request, required=False) is None:
        review = history.review(db, tenant, body["review"])
        store.query(db, "create", tenant, request=request, review=body["review"],
                    stamp=review["stamp"], due=clock.read(body["due"]))
        store.log(db, tenant, request, "open", review=body["review"])
    return store.view(db, tenant, request)


def action(operation, execute):
    def run(db, engine, tenant, head, body):
        request = body["request"]
        row = store.schedule(db, tenant, request)
        return receipts.deliver(db, tenant, request, body, operation,
                                lambda: execute(db, engine, tenant, head, row, body))
    return run


def claim(db, engine, tenant, _head, row, body):
    return reservation.claim(db, engine, tenant, row, body)


def handback(db, engine, tenant, _head, row, body):
    observed = clock.read(body["now"])
    reservation.verify(engine, tenant, row, body, observed)
    store.query(db, "release", tenant, request=row["request"])
    store.log(db, tenant, row["request"], "return", observed, reason=body["reason"])
    return {"state": "waiting", "epoch": row["lease_epoch"]}


def commit(db, engine, tenant, head, row, body):
    if row["plan"]:
        return json.loads(row["plan"])
    observed = clock.read(body["now"])
    reservation.verify(engine, tenant, row, body, observed)
    plan = lifecycle.apply(db, engine, tenant, head,
                           {"request":row["review"], "stamp":row["stamp"], "expect":body["expect"]})
    store.query(db, "complete", tenant, request=row["request"], plan=wire(plan))
    store.log(db, tenant, row["request"], "commit", observed, generation=plan["generation"])
    return plan


def view(db, _engine, tenant, _head, body):
    return store.view(db, tenant, body["request"])


HANDLERS = {"scheduleOpen": open_schedule, "scheduleClaim": action("claim", claim),
            "scheduleReturn": action("return", handback), "scheduleCommit": action("commit", commit),
            "scheduleSweep": reservation.sweep, "scheduleView": view, "schedulePatrol": patrol.view}
MUTATIONS = HANDLERS.keys() - {"scheduleView", "schedulePatrol"}
