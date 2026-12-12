import json

from core.errors import DomainError
from core.impact.store import wire
from . import clock, reservation, store


MAX_CYCLE = 2**63 - 1


def verify_owner(owner):
    if not isinstance(owner, str) or not owner.strip() or len(owner.encode("utf-8")) > 240:
        raise DomainError("invalid_patrol_owner", 422)


def claim(db, tenant, owner, now, lease_ms):
    verify_owner(owner)
    expires = clock.expiry(now, lease_ms)
    store.query(db, "open_patrol", tenant, now=now)
    row = store.query(db, "patrol", tenant).fetchone()
    if row["owner"] is not None:
        if now < row["expires"]:
            raise DomainError("patrol_busy")
        # A delayed worker resumes the same batch horizon after taking ownership.
        cutoff = row["cutoff"]
    else:
        if row["next_due"] is None or now < row["next_due"]:
            raise DomainError("patrol_not_due")
        cutoff = now
    if row["epoch"] == MAX_CYCLE:
        raise DomainError("patrol_exhausted")
    epoch = row["epoch"] + 1
    store.query(db, "patrol_claim", tenant, epoch=epoch, owner=owner, cutoff=cutoff, now=now, expires=expires)
    return {"epoch": epoch, "cutoff": str(cutoff), "expires": str(expires)}


def recorded(db, tenant, owner, now, epoch, period_ms):
    previous = store.query(db, "patrol_receipt", tenant, epoch=epoch).fetchone()
    if previous is None:
        return None
    if previous["owner"] != owner or previous["observed"] != now or previous["period_ms"] != period_ms:
        raise DomainError("patrol_stale")
    return json.loads(previous["result"])


def finish(db, tenant, owner, now, epoch, period_ms):
    verify_owner(owner)
    if not 1 <= epoch <= MAX_CYCLE:
        raise DomainError("patrol_stale")
    clock.expiry(0, period_ms)
    previous = recorded(db, tenant, owner, now, epoch, period_ms)
    if previous is not None:
        return previous
    row = store.query(db, "patrol", tenant).fetchone()
    if row is None or row["owner"] != owner or row["epoch"] != epoch:
        raise DomainError("patrol_stale")
    if not row["started"] <= now < row["expires"]:
        raise DomainError("patrol_stale")
    cutoff = row["cutoff"]
    outcome = reservation.sweep(db, None, tenant, None, {"now": str(cutoff)})
    next_due = now + period_ms if now <= clock.MAX_TIME - period_ms else None
    response = {"epoch": epoch, "cutoff": str(cutoff), "next_due": store.digit_string(next_due), **outcome}
    store.query(db, "patrol_receipt_write", tenant, epoch=epoch, owner=owner, now=now, period_ms=period_ms, result=wire(response))
    store.query(db, "patrol_finish", tenant, next_due=next_due)
    return response


def view(db, _engine, tenant, _head, _body):
    row = store.query(db, "patrol", tenant).fetchone()
    if row is None:
        raise DomainError("unknown_patrol", 404)
    last = store.query(db, "patrol_receipt_last", tenant).fetchone()
    return {"epoch": row["epoch"], "owner": row["owner"], "next_due": store.digit_string(row["next_due"]),
            "cutoff": store.digit_string(row["cutoff"]), "expires": store.digit_string(row["expires"]),
            "last": json.loads(last["result"]) if last else None}
