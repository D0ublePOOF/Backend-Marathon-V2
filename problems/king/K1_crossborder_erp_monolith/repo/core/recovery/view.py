from ..errors import DomainError
from .queries import one, scan


def read(db, tenant, closeout, recovery):
    row = one(db, "first", tenant, recovery)
    if row is None or row["closeout"] != closeout:
        raise DomainError("unknown_recovery", 404)
    result = {key: row[key] for key in ("closeout", "recovery", "base_revision", "revision", "reason", "variance", "station")}
    result["dispatches"] = [dict(row) for row in scan(db, "items", tenant, recovery)]
    result["moves"] = [dict(row) for row in scan(db, "legs", tenant, recovery)]
    return result
