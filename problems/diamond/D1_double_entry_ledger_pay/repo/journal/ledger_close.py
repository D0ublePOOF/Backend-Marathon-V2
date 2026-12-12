from errors import Rejected
from ledger_cursor import pack, unpack
from ledger_slice import records
from ledger_projection import detail
import ledger_queries as query


def page(db, command):
    batch = command["batch"]
    scope = query.scope(db, batch)
    cursor = unpack(command["after"])
    after = cursor[2] if cursor else 0
    rows = query.rows(db, after, command["limit"])
    last = pack(batch, scope["revision"], rows[-1]["revision"]) if rows else None
    return {"batch": batch, "revision": str(scope["revision"]), "total": len(rows),
            "entries": records(db, rows), "next": last}


def voucher(db, command):
    scope = query.scope(db, command["batch"])
    row = query.voucher(db, command["ref"])
    if row is None:
        raise Rejected("MISSING")
    return {"batch": scope["batch"], "entry": detail(row, query.legs(db, row["ref"]))}
