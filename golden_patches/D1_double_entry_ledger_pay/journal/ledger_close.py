from errors import Rejected
from ledger_cursor import pack, unpack
from ledger_slice import records
from ledger_projection import detail
import ledger_queries as query


def _ready(db, batch):
    scope = query.scope(db, batch)
    if scope["state"] == "pending":
        raise Rejected("PENDING")
    if scope["state"] != "published":
        raise Rejected("SUPERSEDED")
    return scope


def _after(value, batch, revision):
    cursor = unpack(value)
    if cursor is None:
        return 0
    if cursor[0] != batch or cursor[1] != revision:
        raise Rejected("CONFLICT")
    if not 1 <= cursor[2] <= revision:
        raise Rejected("INVALID")
    if pack(*cursor) != value:
        raise Rejected("INVALID")
    return cursor[2]


def page(db, command):
    batch = command["batch"]
    scope = _ready(db, batch)
    revision = scope["revision"]
    after = _after(command["after"], batch, revision)
    limit = command["limit"]
    rows = query.rows(db, after, revision, limit + 1)
    entries = rows[:limit]
    current = pack(batch, revision, entries[-1]["revision"]) if len(rows) > limit else None
    counts = query.totals(db, revision)
    return {"batch": batch, "revision": str(revision), "total": counts["posted"] + counts["reversed"],
            "entries": records(db, entries), "next": current}


def voucher(db, command):
    scope = _ready(db, command["batch"])
    row = query.voucher(db, command["ref"], scope["revision"])
    if row is None:
        raise Rejected("MISSING")
    return {"batch": scope["batch"], "entry": detail(row, query.legs(db, row["ref"]))}
