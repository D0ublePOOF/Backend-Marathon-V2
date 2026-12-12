import json

from core.errors import DomainError
from core.impact.store import wire
from . import clock, reservation, store


def claim(db, tenant, owner, now, lease_ms):
    store.query(db, "open_patrol", tenant, now=now)
    row = store.query(db, "patrol", tenant).fetchone()
    if now < row["next_due"]:
        raise DomainError("patrol_not_due")
    if row["owner"] not in (None, owner):
        raise DomainError("patrol_busy")
    epoch = row["epoch"] + 1
    expires = clock.expiry(now, lease_ms)
    store.query(db, "patrol_claim", tenant, epoch=epoch, owner=owner, now=now, expires=expires)
    return {"epoch": epoch, "cutoff": str(now), "expires": str(expires)}


def finish(db, tenant, owner, now, epoch, period_ms):
    row = store.query(db, "patrol", tenant).fetchone()
    if row is None or row["owner"] != owner:
        raise DomainError("patrol_stale")
    outcome = reservation.sweep(db, None, tenant, None, {"now": str(now)})
    next_due = clock.expiry(now, period_ms)
    response = {"epoch": epoch, "cutoff": str(now), "next_due": str(next_due), **outcome}
    store.query(db, "patrol_receipt_write", tenant, epoch=epoch, owner=owner, now=now, result=wire(response))
    store.query(db, "patrol_finish", tenant, next_due=next_due)
    return response


def view(db, _engine, tenant, _head, _body):
    row = store.query(db, "patrol", tenant).fetchone()
    if row is None:
        raise DomainError("unknown_patrol", 404)
    last = store.query(db, "patrol_receipt_last", tenant).fetchone()
    return {"epoch": row["epoch"], "owner": row["owner"], "next_due": str(row["next_due"]),
            "cutoff": store.digit_string(row["cutoff"]), "expires": store.digit_string(row["expires"]),
            "last": json.loads(last["result"]) if last else None}
