import re
from datetime import date

MODES = {"none", "following", "preceding", "modified_following", "modified_preceding"}


def label(x):
    if not isinstance(x, str) or not x.strip() or len(x.encode("utf-8")) > 160:
        raise ValueError("label")
    return x


def positive(x, width, allow_zero=False):
    if (
        not isinstance(x, str)
        or not re.fullmatch(r"0|[1-9][0-9]*", x, re.ASCII)
        or len(x) > width
        or (not allow_zero and x == "0")
    ):
        raise ValueError("decimal")
    return x


def terms(b):
    first = b.get("start")
    if not isinstance(first, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", first):
        raise ValueError("period")
    mode = b.get("convention")
    delay = b.get("lag", 0)
    if not isinstance(mode, str) or mode not in MODES or type(delay) is not int or not 0 <= delay <= 31:
        raise ValueError("roll")
    weights = b.get("weights")
    if not isinstance(weights, list) or not 1 <= len(weights) <= 24:
        raise ValueError("weights")
    weights = [positive(x, 12, True) for x in weights]
    if not any(int(x) for x in weights):
        raise ValueError("no weight")
    days = b.get("holidays", [])
    if not isinstance(days, list) or len(days) > 366:
        raise ValueError("holidays")
    for day in days:
        if (
            not isinstance(day, str)
            or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day)
            or date.fromisoformat(day).isoformat() != day
        ):
            raise ValueError("holiday")
    edition = positive(b.get("revision"), 19)
    if int(edition) > 9223372036854775807:
        raise ValueError("edition")
    return dict(
        invoice=label(b.get("invoice")),
        schedule=label(b.get("schedule")),
        revision=edition,
        start=first,
        weights=weights,
        convention=mode,
        holidays=sorted(set(days)),
        lag=delay,
    )
