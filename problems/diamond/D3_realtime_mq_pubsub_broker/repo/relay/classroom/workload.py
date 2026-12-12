from .params import ATTEMPTS, COLORS, statements


def inflight(db, ident, clock):
    active = dict.fromkeys(COLORS, 0)
    for row in db.execute(statements["active_group"], {**ident, "now": clock}):
        active[row["color"]] = row["amount"]
    return active


def availability(db, ident, clock):
    count = {color: {"waiting": 0, "delayed": 0} for color in COLORS}
    for row in db.execute(statements["ready_group"], {**ident, "now": clock, "limit": ATTEMPTS}):
        count[row["color"]] = {"waiting": row["waiting"], "delayed": row["delayed"]}
    return count
