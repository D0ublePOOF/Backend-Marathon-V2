def equal(actual, expected):
    assert actual == expected, (actual, expected)


def mark(tenant, ticket, stamp, owner, epoch, now, deadline):
    fields = ([field.encode("utf-8") for field in ("schedule-lease-v1",tenant,ticket,stamp,owner)] +
              [number.to_bytes(8,"big") for number in (epoch,now,deadline)])
    h = 0xcbf29ce484222325
    for part in fields:
        for b in len(part).to_bytes(4,"big") + part:
            h = ((h ^ b) * 0x100000001b3) & (2**64 - 1)
    return f"{h:016x}"
