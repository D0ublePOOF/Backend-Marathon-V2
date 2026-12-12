def summarize(command, ordinal, items):
    counts = dict(ready=0,leased=0,delayed=0,acked=0,dead=0)
    for item in items:
        counts[item["state"]] += 1
    acknowledged = [r["seq"] for r in items if r["state"]=="acked"]
    return {**{key:command[key] for key in ("lane","group","mark","now")}, "ordinal":len(items),
            "last":items[-1]["seq"] if items else 0,"floor":max(acknowledged,default=0),"counts":counts}
