from . import control_store as control, counter, gate_store, view, workload
from .lifecycle_write import note
from .mortality import expire_exhausted
from .params import ATTEMPTS, scope, statements
from .schedule import observed
from token_id import issue


def candidate(db, ident, color):
    return db.execute(statements["ready"], {**ident, "color": color}).fetchone()


def reserve(db, ident, row, command):
    until = command["now"] + command["lease"]
    token = issue(row, row["attempts"] + 1, command["worker"])
    changed = db.execute(statements["take"], {**ident, "seq": row["seq"], "worker": command["worker"],
                         "token": token, "until": until, "prior_attempt": row["attempts"],
                         "generation": row["generation"]}).rowcount
    if not changed:
        return None
    control.clear(db, {**ident, "seq": row["seq"]})
    note(db, ident, row, "claimed", command["now"], row["due"],
         worker=command["worker"], attempt=row["attempts"] + 1)
    return view.leased(row, token, until)


def pick(db, command, ident, schedule, first, free):
    scanned = set()
    for offset in range(len(schedule)):
        slot = (first + offset) % len(schedule)
        color = schedule[slot]
        if color in scanned or free[color] <= 0:
            continue
        scanned.add(color)
        row = candidate(db, ident, color)
        if row is None:
            continue
        leased = reserve(db, ident, row, command)
        if leased is not None:
            free[color] -= 1
            return (slot + 1) % len(schedule), leased
    return first, None


def claim(db, command):
    group = scope(command)
    _, schedule = observed(db, group)
    ident = {**group, "now": command["now"], "limit": ATTEMPTS}
    expire_exhausted(db, ident)
    _, limits = gate_store.read(db, group)
    active = workload.inflight(db, group, command["now"])
    free = {color: limits[color] - active[color] for color in limits}
    initial = counter.position(db, group) % len(schedule)
    slot = initial
    rows = []
    for _ in range(command["count"]):
        slot, leased = pick(db, command, ident, schedule, slot, free)
        if leased is None:
            break
        rows.append(leased)
    if rows and slot != initial:
        counter.advance(db, group, slot)
    return {"items": rows}
