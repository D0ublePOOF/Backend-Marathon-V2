from collections import Counter
from .queries import scan, submit
from .stock import restore, simulate


def capture(db, tenant, closeout):
    movements = scan(db, "moves", tenant, closeout)
    simulate(db, tenant, movements)
    return movements


def save(db, tenant, recovery, movements):
    sequence = Counter()
    for item in movements:
        restore(db, tenant, item)
        for warehouse, units in ((item["destination"], -item["units"]), (item["source"], item["units"])):
            line = item["line"]
            sequence[line] += 1
            submit(db, "ledger", tenant, warehouse, recovery, units, "dock-recovery")
            submit(db, "write_leg", tenant, recovery, line, sequence[line], warehouse, units)
