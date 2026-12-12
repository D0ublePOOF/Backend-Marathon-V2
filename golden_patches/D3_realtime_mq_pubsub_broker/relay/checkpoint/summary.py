def summarize(command, ordinal, items):
    counts = dict(ready=0,leased=0,delayed=0,acked=0,dead=0)
    floor, blocked = 0, False
    for item in items:
        counts[item["state"]] += 1
        if not blocked:
            if item["state"] == "acked":
                floor = item["seq"]
            else:
                blocked = True
    return {**{key:command[key] for key in ("lane","group","mark","now")}, "ordinal":ordinal,
            "last":items[-1]["seq"] if items else 0, "floor":floor,"counts":counts}
