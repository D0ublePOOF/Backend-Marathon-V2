from ..errors import DomainError
from .commit import save_closeout
from .fingerprint import signature
from .payload import rows
from .planner import plan
from .station import station
from .view import existing, read


def dispatch(db, engine, action, body, revision):
    tenant, key = body["tenant"], body["closeout"]
    if action == "closeout-view":
        return read(db, tenant, key)
    operations = rows(body)
    expected = body["revision"]
    document = signature(expected, operations)
    prior = existing(db, tenant, key)
    if prior is not None:
        if prior["input"] != document:
            raise DomainError("document_conflict")
        return read(db, tenant, key)
    if expected != revision:
        raise DomainError("stale_book")
    slips = list(plan(db, engine, tenant, operations))
    save_closeout(db, tenant, key, expected, revision + 1, document, station(body), slips)
    return read(db, tenant, key)
