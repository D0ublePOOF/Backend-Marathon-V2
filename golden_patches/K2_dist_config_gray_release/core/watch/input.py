from ..errors import DomainError


def invalid():
    raise DomainError("watch_packet", 422)


def name(value):
    if not isinstance(value, str) or not value:
        invalid()
    return value


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        invalid()
    return value


def rows(value, limit, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= limit:
        invalid()
    return value


def unique(entries):
    if len(entries) != len(set(entries)):
        invalid()


def read_packet(packet):
    if not isinstance(packet, dict):
        invalid()
    generation = integer(packet.get("generation"), 0, 2**53 - 1)
    cut = integer(packet.get("cut"), 0, 2**53 - 1)
    rooms = {}
    span = None
    for row in rows(packet.get("rooms"), 12, 1):
        if not isinstance(row, dict):
            invalid()
        room = name(row.get("room"))
        slots = [integer(n, 0, 8) for n in rows(row.get("slots"), 24, 1)]
        if room in rooms or span is not None and len(slots) != span:
            invalid()
        rooms[room] = slots
        span = len(slots)
    visits = []
    for row in rows(packet.get("visits"), 18):
        if not isinstance(row, dict):
            invalid()
        start = integer(row.get("from"), 0, span - 1)
        finish = integer(row.get("until"), start + 1, span)
        choices = [name(item) for item in rows(row.get("choices"), len(rooms), 1)]
        unique(choices)
        if row.get("lane") not in ("stable", "candidate", "all") or any(r not in rooms for r in choices):
            invalid()
        line = name(row["line"]) if "line" in row else None
        visits.append(dict(ticket=name(row.get("ticket")), subject=name(row.get("subject")),
                           lane=row["lane"], priority=integer(row.get("priority"), 0, 99),
                           start=start, end=finish, choices=sorted(choices), line=line))
    unique([visit["ticket"] for visit in visits])
    visits.sort(key=lambda row: (row["priority"], row["ticket"]))
    return {"generation": generation, "cut": cut, "rooms": rooms, "visits": visits}
