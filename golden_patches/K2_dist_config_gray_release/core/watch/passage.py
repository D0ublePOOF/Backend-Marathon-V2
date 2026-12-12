from collections import deque
import json

from ..errors import DomainError
from . import archive
from .input import integer


def crews(selected):
    members = {}
    for i, row in enumerate(selected):
        if row["line"] is None:
            key = ("single", row["ticket"])
        else:
            key = ("line", row["line"])
        members.setdefault(key, []).append(i)
    return list(members.values())


def read_positions(sheet, selected):
    assigned = {row["ticket"]: row["room"] for row in sheet["assigned"]}
    return tuple(assigned[row["ticket"]] for row in selected)


def options(selected, groups):
    allowed = []
    for members in groups:
        common = set(selected[members[0]]["choices"])
        for i in members[1:]:
            common.intersection_update(selected[i]["choices"])
        allowed.append(sorted(common))
    return allowed


def loads(selected, positions, capacity):
    free = {room: slots.copy() for room, slots in capacity.items()}
    for row, room in zip(selected, positions):
        for tick in range(row["start"], row["end"]):
            free[room][tick] -= 1
    return free


def moves(selected, groups, allowed, positions, capacity):
    free = loads(selected, positions, capacity)
    for group, rooms in zip(groups, allowed):
        for room in rooms:
            if room == positions[group[0]]:
                continue
            demand = [0] * len(capacity[room])
            for i in group:
                for tick in range(selected[i]["start"], selected[i]["end"]):
                    demand[tick] += 1
            if any(need > count for need,count in zip(demand,free[room])):
                continue
            after = list(positions)
            for i in group:
                after[i] = room
            yield tuple(after), {"tickets": [selected[i]["ticket"] for i in group], "room": room}


def route(selected, capacity, start, finish):
    groups = crews(selected)
    allowed = options(selected, groups)
    pending = deque([start])
    previous = {start: None}
    while pending:
        state = pending.popleft()
        if state == finish:
            steps = []
            while previous[state] is not None:
                state, step = previous[state]
                steps.append(step)
            return list(reversed(steps))
        for following, step in moves(selected, groups, allowed, state, capacity):
            if following not in previous:
                previous[following] = (state, step)
                pending.append(following)
    return None


def passage(db, tenant, book, body):
    origin = integer(body.get("edition"), 1, 2**53-1)
    target = integer(body.get("target"), 1, 2**53-1)
    before = archive.edition(db, tenant, book, origin)
    after = archive.edition(db, tenant, book, target)
    record = archive.original(db, tenant, book)
    selected = json.loads(record["selected"])
    capacity = json.loads(record["capacity"])
    if len(selected) > 6 or len(capacity) > 4:
        raise DomainError("watch_route", 422)
    start = read_positions(before, selected)
    finish = read_positions(after, selected)
    steps = route(selected, capacity, start, finish)
    return {"book": book, "source": origin, "target": target, "possible": steps is not None,
            "distance": len(steps) if steps is not None else None, "steps": steps or []}
