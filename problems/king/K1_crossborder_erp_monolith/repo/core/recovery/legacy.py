from ..errors import DomainError
from .queries import scan, submit


def overnight(db, tenant, closeout, recovery):
    for row in scan(db, "moves", tenant, closeout):
        units = row["units"]
        changed = submit(db, "sub", units, tenant, row["destination"], units)
        if changed != 1:
            raise DomainError("dock_stock_changed")
        submit(db, "plus", units, tenant, row["source"])
        submit(db, "ledger", tenant, row["source"], recovery, units, "dock-recovery")
