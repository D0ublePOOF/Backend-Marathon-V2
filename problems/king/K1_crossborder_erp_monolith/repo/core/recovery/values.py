from ..errors import DomainError
from .queries import scan, submit


def collect(db, engine, tenant, closeout):
    rows = [(row["line"], row["ref"], row["variance"]) for row in scan(db, "group", tenant, closeout)]
    total, = engine.call("closeout-recovery-sum", *(row[2] for row in rows))
    if str(int(total)) != total:
        raise DomainError("closing_engine_reply", 503)
    return total, rows


def save(db, tenant, recovery, rows):
    for line, ref, amount in rows:
        submit(db, "write_item", tenant, recovery, line, ref, str(-int(amount)))
