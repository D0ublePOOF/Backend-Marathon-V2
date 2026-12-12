from collections import Counter
from ..errors import DomainError
from .atoms import Transfer
from .queries import many, run


def view(db, tenant):
    return {row["warehouse"]: row["on_hand"] for row in many(db, "view_stock", tenant)}


def transfers(received, requested, destination, stock):
    subtotal = Counter()
    for row in received:
        if row["units"] <= 0:
            raise DomainError("incomplete_return")
        subtotal[row["warehouse"]] += row["units"]
    if sum(subtotal.values()) != requested:
        raise DomainError("incomplete_return")
    staged = []
    for source, units in sorted(subtotal.items()):
        if source == destination:
            continue
        if stock.get(source, 0) < units:
            raise DomainError("dock_stock_changed")
        stock[source] -= units
        stock[destination] += units
        staged.append(Transfer(source, destination, units))
    return tuple(staged)


def save(db, tenant, ref, entry):
    if run(db, "remove_stock", entry.units, tenant, entry.source, entry.units) != 1:
        raise DomainError("dock_stock_changed")
    if run(db, "add_stock", entry.units, tenant, entry.destination) != 1:
        raise DomainError("unknown_dock", 404)
    run(db, "move_ledger", tenant, entry.source, ref, -entry.units, "dock-out")
    run(db, "move_ledger", tenant, entry.destination, ref, entry.units, "dock-in")
