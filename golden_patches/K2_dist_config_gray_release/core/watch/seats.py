from functools import lru_cache


def arrange(visits, capacity, fixed=None):
    rooms = sorted(capacity)
    room_no = {room: i for i, room in enumerate(rooms)}
    lines = sorted({v["line"] for v in visits if v["line"] is not None})
    line_no = {line: i for i, line in enumerate(lines)}
    pinned = fixed or {}
    initial = tuple(tuple(capacity[room]) for room in rooms)

    @lru_cache(maxsize=32768)
    def place(index, free, bindings):
        if index == len(visits):
            return (), free
        row = visits[index]
        group = line_no.get(row["line"])
        choices = row["choices"]
        if row["ticket"] in pinned:
            room = pinned[row["ticket"]]
            choices = (room,) if room in choices else ()
        for room in choices:
            r = room_no[room]
            if group is not None and bindings[group] not in (-1, r):
                continue
            current = free[r]
            if min(current[row["start"]:row["end"]]) == 0:
                continue
            slots = tuple(n - int(row["start"] <= t < row["end"]) for t, n in enumerate(current))
            remaining = free[:r] + (slots,) + free[r+1:]
            links = bindings if group is None else bindings[:group] + (r,) + bindings[group+1:]
            tail = place(index + 1, remaining, links)
            if tail is not None:
                path, final = tail
                return (room,) + path, final
        return None

    result = place(0, initial, (-1,) * len(lines))
    if result is None:
        return None
    selection, free = result
    return ([{"ticket": visit["ticket"], "room": room} for visit, room in zip(visits, selection)],
            {room: list(slots) for room, slots in zip(rooms, free)})


def conflict(visits, capacity):
    remaining = list(visits)
    for row in reversed(visits):
        trial = [v for v in remaining if v["ticket"] != row["ticket"]]
        if arrange(trial, capacity) is None:
            remaining = trial
    return [v["ticket"] for v in remaining]
