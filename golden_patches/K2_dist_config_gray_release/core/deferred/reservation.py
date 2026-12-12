from core.errors import DomainError
from . import clock, store


def token(engine, tenant, row, epoch, owner, observed, deadline):
    fields = (tenant, row["request"], row["stamp"], owner)
    result, = engine.call("lease", *(value.encode("utf-8").hex() for value in fields),
                          epoch, observed, deadline)
    return result


def release(db, tenant, row, observed, event, **extra):
    request = row["request"]
    store.query(db, "release", tenant, request=request)
    store.log(db, tenant, request, event, observed, epoch=row["lease_epoch"], owner=row["owner"], **extra)


def start_of_lease(db, tenant, row):
    return store.query(db, "last_claim", tenant, request=row["request"]).fetchone()[0]


def claim(db, engine, tenant, row, body):
    observed = clock.read(body["now"])
    duration = clock.read(body["duration"])
    deadline = clock.expiry(observed, duration)
    if row["state"] == "complete":
        raise DomainError("schedule_complete")
    if observed < row["due"]:
        raise DomainError("schedule_not_due")
    floor = store.query(db, "latest_clock", tenant, request=row["request"]).fetchone()[0]
    if floor is not None and observed < floor:
        raise DomainError("schedule_clock_behind")
    if row["state"] == "leased":
        if observed < row["deadline"]:
            raise DomainError("schedule_leased")
        release(db, tenant, row, observed, "expire")
    epoch = row["lease_epoch"] + 1
    owner = body["owner"]
    lease = token(engine, tenant, row, epoch, owner, observed, deadline)
    store.query(db, "claim", tenant, request=row["request"], epoch=epoch, deadline=deadline,
                owner=owner, lease=lease)
    store.log(db, tenant, row["request"], "claim", observed, epoch=epoch, owner=owner, deadline=str(deadline))
    return {"lease": lease, "epoch": epoch, "deadline": str(deadline)}


def verify(db, engine, tenant, row, body, observed):
    if row["state"] != "leased" or row["owner"] != body["owner"] or row["lease"] != body["lease"]:
        raise DomainError("lease_stale")
    start = start_of_lease(db, tenant, row)
    if not start <= observed < row["deadline"]:
        raise DomainError("lease_stale")
    witness = token(engine, tenant, row, row["lease_epoch"], row["owner"], start, row["deadline"])
    if witness != row["lease"]:
        raise DomainError("inconsistent_lease", 503)


def sweep(db, _engine, tenant, _head, body):
    observed = clock.read(body["now"])
    rows = list(store.query(db, "expired", tenant, observed=observed))
    for row in rows:
        release(db, tenant, row, observed, "expire")
    return {"expired": [row["request"] for row in rows]}
