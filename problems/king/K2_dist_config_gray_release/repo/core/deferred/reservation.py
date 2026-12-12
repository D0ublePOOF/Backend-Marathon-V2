from core.errors import DomainError
from . import clock, store


def token(engine, tenant, row, epoch, owner, deadline):
    result, = engine.call("lease", tenant.encode().hex(), row["request"].encode().hex(),
                          row["stamp"], epoch, owner.encode().hex(), deadline)
    return result


def claim(db, engine, tenant, row, body):
    observed = clock.read(body["now"])
    if row["state"] == "complete":
        raise DomainError("schedule_complete")
    if observed < row["due"]:
        raise DomainError("schedule_not_due")
    if row["owner"] and row["owner"] != body["owner"]:
        raise DomainError("schedule_leased")
    epoch = row["lease_epoch"] + 1
    deadline = clock.expiry(observed, clock.read(body["duration"]))
    lease = token(engine, tenant, row, epoch, body["owner"], deadline)
    store.query(db, "claim", tenant, request=row["request"], epoch=epoch, deadline=deadline,
                owner=body["owner"], lease=lease)
    store.log(db, tenant, row["request"], "claim", observed, epoch=epoch, owner=body["owner"])
    return {"lease": lease, "epoch": epoch, "deadline": str(deadline)}


def verify(engine, tenant, row, body, observed):
    if row["owner"] != body["owner"]:
        raise DomainError("lease_stale")


def sweep(db, _engine, tenant, _head, body):
    observed = clock.read(body["now"])
    rows = list(store.query(db, "expired", tenant, observed=observed))
    for row in rows:
        store.query(db, "release", tenant, request=row["request"])
    return {"expired": [row["request"] for row in rows]}
