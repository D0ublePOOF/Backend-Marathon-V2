from . import control_store as control, counter, view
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
    return view.leased(row, token, until)


def claim(db, command):
    group = scope(command)
    _, schedule = observed(db, group)
    ident = {**group, "now": command["now"], "limit": ATTEMPTS}
    rows = []
    for _ in range(command["count"]):
        for color in dict.fromkeys(schedule):
            row = candidate(db, ident, color)
            if row is not None:
                leased = reserve(db, ident, row, command)
                if leased:
                    rows.append(leased)
                break
        else:
            break
    return {"items": rows}
