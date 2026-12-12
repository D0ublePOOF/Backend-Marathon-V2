from ..errors import DomainError
from .queries import scan, submit


def simulate(db, tenant, inputs):
    stock = {row["warehouse"]: row["on_hand"] for row in scan(db, "goods", tenant)}
    for item in inputs:
        dest, orig, units = item["destination"], item["source"], item["units"]
        if units < 1 or dest == orig or stock.get(dest, 0) < units:
            raise DomainError("dock_stock_changed")
        stock[dest] -= units
        stock[orig] += units


def restore(db, tenant, record):
    dest, orig, units = record["destination"], record["source"], record["units"]
    if submit(db, "sub", units, tenant, dest, units) != 1:
        raise DomainError("dock_stock_changed")
    if submit(db, "plus", units, tenant, orig) != 1:
        raise DomainError("unknown_dock", 404)
