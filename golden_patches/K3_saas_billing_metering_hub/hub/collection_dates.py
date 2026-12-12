from installment_amounts import installments as split_amounts
from datetime import datetime, timezone, timedelta
from calendar_times import preview


def business_date(start, holidays, convention):
    def walk(direction):
        current = start
        while current.weekday() >= 5 or current.isoformat() in holidays:
            current += timedelta(days=direction)
        return current

    if convention == "none":
        return start
    direction = 1 if convention.endswith("following") else -1
    candidate = walk(direction)
    if convention.startswith("modified_") and (candidate.year, candidate.month) != (
        start.year,
        start.month,
    ):
        return walk(-direction)
    return candidate


def installments(definition, spec, principal):
    count = len(spec["weights"])
    calendar = [r for r in preview(definition, spec["revision"]) if r["period"] >= spec["start"]][:count]
    if len(calendar) != count or calendar[0]["period"] != spec["start"]:
        return None
    zone = timezone(timedelta(minutes=definition["offset"]))
    rows = []
    amounts = split_amounts(principal, spec["weights"])
    for entry, amount in zip(calendar, amounts, strict=True):
        instant = datetime.fromtimestamp(entry["due"], zone)
        base = instant.date() + timedelta(days=spec["lag"])
        adjusted = business_date(base, set(spec["holidays"]), spec["convention"])
        local = datetime.combine(adjusted, instant.timetz())
        rows.append(
            dict(
                period=entry["period"],
                date=adjusted.isoformat(),
                due=int(local.timestamp()),
                minor=amount,
            )
        )
    return rows
