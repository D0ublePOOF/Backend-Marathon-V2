from installment_amounts import installments as split_amounts
from datetime import datetime, timezone, timedelta
from calendar_times import preview


def installments(definition, spec, principal):
    start = spec.get("start", "")
    months = [r for r in preview(definition, spec["revision"]) if r["period"] >= start][
        : len(spec["weights"])
    ]
    out = []
    amounts = split_amounts(principal, spec["weights"][: len(months)])
    for entry, amount in zip(months, amounts, strict=True):
        moment = datetime.fromtimestamp(entry["due"], timezone.utc) + timedelta(days=spec["lag"])
        if spec["convention"] != "none" and moment.weekday() >= 5:
            moment += timedelta(days=7 - moment.weekday())
        out.append(
            dict(
                period=entry["period"],
                date=moment.date().isoformat(),
                due=int(moment.timestamp()),
                minor=amount,
            )
        )
    return out
