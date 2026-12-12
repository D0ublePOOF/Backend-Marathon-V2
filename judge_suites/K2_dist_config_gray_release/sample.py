def same(actual, expected):
    assert actual == expected, (actual, expected)


def post(s, op, tenant, station=0, version="v3", **fields):
    status, reply = s.send(op, {"tenant":tenant, **fields}, version, station)
    assert status == 200, f"{op}: expected HTTP 200, got {status}, {reply}"
    return reply


def bucket(salt, subject):
    state = 2166136261
    for field in (salt, subject):
        data = field.encode("utf-8")
        for byte in len(data).to_bytes(4,"big") + data:
            state = ((state ^ byte) * 16777619) & 0xffffffff
    return state % 10000


def digest(target, salt, weight, subjects):
    state = 0xcbf29ce484222325
    data = [b"roster-v1", target.to_bytes(8,"big"), salt.encode("utf-8"), weight.to_bytes(4,"big"),
            len(subjects).to_bytes(4,"big")]
    entries = []
    for subject in sorted(subjects, key=lambda value: value.encode("utf-8")):
        slot = bucket(salt, subject)
        enters = slot < weight
        data.extend((subject.encode("utf-8"), slot.to_bytes(4,"big"), bytes([enters])))
        entries.append({"subject":subject,"bucket":slot,"candidate":enters})
    for field in data:
        for byte in len(field).to_bytes(4,"big") + field:
            state = ((state ^ byte) * 0x100000001b3) & 0xffffffffffffffff
    return f"{state:016x}", entries
