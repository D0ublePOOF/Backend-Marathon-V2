from collections import defaultdict
from .queries import many, one
from ..errors import DomainError


def existing(db, tenant, closeout):
    return one(db, "header", tenant, closeout)


def read(db, tenant, closeout):
    item = existing(db, tenant, closeout)
    if item is None:
        raise DomainError("unknown_closeout", 404)
    moves = defaultdict(list)
    for row in many(db, "movements", tenant, closeout):
        moves[row["line"]].append({key: row[key] for key in ("source", "destination", "units")})
    rows = [{**dict(row), "moves": moves[row["line"]]} for row in many(db, "slips", tenant, closeout)]
    return {key: item[key] for key in ("closeout", "base_revision", "revision", "variance", "station")} | {"dispatches": rows}
