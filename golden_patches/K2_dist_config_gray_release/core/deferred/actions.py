from core.errors import DomainError
from core.impact import history, lifecycle
from core.impact import store as impact_store
from . import clock, patrol, receipts, reservation, store


def open_schedule(db, _engine, tenant, head, body):
    request = body["request"]
    due = clock.read(body["due"])
    previous = store.schedule(db, tenant, request, required=False)
    if previous is not None:
        if (previous["review"], previous["stamp"], previous["due"]) != (body["review"], body["stamp"], due):
            raise DomainError("request_conflict")
        return {"request": request, "review": previous["review"], "due": body["due"], "stamp": previous["stamp"]}
    review = history.review(db, tenant, body["review"])
    lifecycle.validate_stamp(body, review)
    if impact_store.read(db, "execution", tenant, body["review"]) is not None:
        raise DomainError("review_executed")
    if review["source"] != head["generation"]:
        raise DomainError("stale_generation")
    store.query(db, "create", tenant, request=request, review=body["review"], stamp=review["stamp"], due=due)
    store.log(db, tenant, request, "open", review=body["review"], due=body["due"])
    return {"request": request, "review": body["review"], "due": body["due"], "stamp": review["stamp"]}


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
    reason = body["reason"]
    if not isinstance(reason, str) or not reason.strip() or len(reason.encode("utf-8")) > 480:
        raise DomainError("invalid_return_reason", 422)
    reservation.verify(db, engine, tenant, row, body, observed)
    reservation.release(db, tenant, row, observed, "return", reason=reason)
    return {"state": "waiting", "epoch": row["lease_epoch"]}


def commit(db, engine, tenant, head, row, body):
    observed = clock.read(body["now"])
    reservation.verify(db, engine, tenant, row, body, observed)
    review = history.review(db, tenant, row["review"])
    if impact_store.read(db, "execution", tenant, row["review"]) is not None:
        raise DomainError("review_executed")
    if head["generation"] != review["source"]:
        raise DomainError("stale_generation")
    plan = lifecycle.apply(db, engine, tenant, head,
                           {"request": row["review"], "stamp": row["stamp"], "expect": body["expect"]})
    store.query(db, "complete", tenant, request=row["request"], plan=impact_store.wire(plan))
    store.log(db, tenant, row["request"], "commit", observed, generation=plan["generation"],
              epoch=row["lease_epoch"], owner=row["owner"])
    return plan


def view(db, _engine, tenant, _head, body):
    return store.view(db, tenant, body["request"])


HANDLERS = {"scheduleOpen": open_schedule, "scheduleClaim": action("claim", claim),
            "scheduleReturn": action("return", handback), "scheduleCommit": action("commit", commit),
            "scheduleSweep": reservation.sweep, "scheduleView": view, "schedulePatrol": patrol.view}
MUTATIONS = HANDLERS.keys() - {"scheduleView", "schedulePatrol"}
