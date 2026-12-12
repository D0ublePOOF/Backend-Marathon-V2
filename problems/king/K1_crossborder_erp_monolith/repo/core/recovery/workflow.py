from ..errors import DomainError
from .duplicate import check
from .fingerprint import signature
from . import movement, values
from .origin import verify
from .request import revision_and_reason
from .store import save
from .view import read


def dispatch(db, engine, action, body, revision):
    tenant, closeout, recovery = (body[key] for key in ("tenant", "closeout", "recovery"))
    if action == "closeout-recovery-view":
        return read(db, tenant, closeout, recovery)

    requested, reason = revision_and_reason(body)
    stamp = signature(closeout, requested, reason)
    if check(db, tenant, recovery, closeout, stamp) is not None:
        return read(db, tenant, closeout, recovery)
    if revision != requested:
        raise DomainError("stale_book")
    source = verify(db, tenant, closeout)
    legs = movement.capture(db, tenant, closeout)
    total, rows = values.collect(db, engine, tenant, closeout)
    if int(total) + int(source["variance"]) != 0:
        raise DomainError("unbalanced_recovery")
    save(db, body, revision, total, stamp)
    values.save(db, tenant, recovery, rows)
    movement.save(db, tenant, recovery, legs)
    return read(db, tenant, closeout, recovery)
