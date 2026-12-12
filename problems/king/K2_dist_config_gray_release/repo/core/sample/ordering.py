def parse(records, size):
    if len(records) != size:
        raise ValueError("sample count changed")
    result = []
    for record in records:
        slot, branch = record.split(":")
        index = int(slot)
        if not 0 <= index < 10_000 or branch not in ("0", "1"):
            raise ValueError("invalid sample bucket")
        result.append((index, branch == "1"))
    return result
