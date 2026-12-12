from functools import lru_cache
import json

from ..errors import DomainError
from . import archive, wall
from .input import integer, name
from .seats import arrange


def least_disruption(visits, capacity, previous, pinned):
    rooms = sorted(capacity)
    numbers = {room: i for i, room in enumerate(rooms)}
    groups = sorted({row["line"] for row in visits if row["line"] is not None})
    group_no = {line: i for i, line in enumerate(groups)}

    @lru_cache(maxsize=32768)
    def complete(index, free, bindings):
        if index == len(visits):
            return (0, 0, ())
        v = visits[index]
        old = previous[v["ticket"]]
        candidates = [old] if v["ticket"] in pinned else v["choices"]
        group = group_no.get(v["line"])
        best = None
        for room in candidates:
            r = numbers[room]
            if group is not None and bindings[group] not in (-1, r):
                continue
            slots = free[r]
            left, right = v["start"], v["end"]
            if min(slots[left:right]) == 0:
                continue
            occupied = slots[:left] + tuple(n - 1 for n in slots[left:right]) + slots[right:]
            next_free = free[:r] + (occupied,) + free[r+1:]
            next_binding = bindings if group is None else bindings[:group] + (r,) + bindings[group+1:]
            following = complete(index + 1, next_free, next_binding)
            if following is None:
                continue
            count, duration, order = following
            cost = (count + int(room != old), duration + ((right-left) if room != old else 0), (room,) + order)
            if best is None or cost < best:
                best = cost
            if best[0] == 0:
                break
        return best

    solution = complete(0, tuple(tuple(capacity[r]) for r in rooms), (-1,) * len(groups))
    if solution is None:
        return None
    return {row["ticket"]: room for row, room in zip(visits, solution[2])}


def relief(db, tenant, book, body):
    number = integer(body["edition"], 1, 2**53-1) if "edition" in body else None
    sheet = archive.edition(db, tenant, book, number)
    original = archive.original(db, tenant, book)
    visits = json.loads(original["selected"])
    rooms = json.loads(original["packet"])["rooms"]
    cut = integer(body.get("cut"), 0, 2**53-1)
    capacity = wall.capacities(db, tenant, rooms, cut)
    previous = {row["ticket"]: row["room"] for row in sheet["assigned"]}
    pins = body.get("pinned", [])
    if not isinstance(pins, list) or any(not isinstance(k, str) or k not in previous for k in pins) or len(pins) != len(set(pins)):
        raise DomainError("watch_packet", 422)
    pinned = {k: previous[k] for k in pins}
    assignment = least_disruption(visits, capacity, previous, pinned)
    moved, blocked = [], []
    if assignment is None:
        remaining = list(visits)
        for visit in reversed(visits):
            trial = [v for v in remaining if v["ticket"] != visit["ticket"]]
            if arrange(trial, capacity, pinned) is None:
                remaining = trial
        blocked = [v["ticket"] for v in remaining]
        assigned, free = [], capacity
    else:
        assigned, free = arrange(visits, capacity, assignment)
        moved = [v["ticket"] for v in visits if assignment[v["ticket"]] != previous[v["ticket"]]]
    return dict(sheet, cut=cut, assigned=assigned, free=free, blocked=blocked, moved=moved)
