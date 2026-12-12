from . import gate_store, workload
from .params import COLORS, scope


def monitor(db, command):
    ident = scope(command)
    clock = command["now"]
    edition, limits = gate_store.read(db, ident)
    active = workload.inflight(db, ident, clock)
    queue = workload.availability(db, ident, clock)
    colors = {color: {**queue[color], "active": active[color], "limit": limits[color],
                      "slots": max(0, limits[color] - active[color])} for color in COLORS}
    return {"edition": edition, "colors": colors}
