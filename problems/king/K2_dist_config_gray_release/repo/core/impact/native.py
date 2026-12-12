from core.errors import DomainError


def enum(record):
    sections = record.split(":")
    if len(sections) != 4:
        raise DomainError("invalid_impact_frame", 503)
    p, x, q, y = sections
    if not p.isdecimal() or not q.isdecimal() or x not in ("0", "1") or y not in ("0", "1"):
        raise DomainError("invalid_impact_frame", 503)
    slots = (int(p), int(q))
    if any(not 0 <= slot < 10000 for slot in slots):
        raise DomainError("invalid_impact_frame", 503)
    return ((slots[0], x == "1"), (slots[1], y == "1"))


def compare(engine, before, after, roster):
    raw = ",".join(label.encode("utf-8").hex() for label in roster)
    replies = engine.call("impact", before["salt"].encode("utf-8").hex(), before["weight"],
                          after["salt"].encode("utf-8").hex(), after["weight"], raw)
    if len(replies) != len(roster):
        raise DomainError("invalid_impact_frame", 503)
    return [enum(packet) for packet in replies]
