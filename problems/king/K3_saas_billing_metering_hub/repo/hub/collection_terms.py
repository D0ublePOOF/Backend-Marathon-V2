def label(x):
    return str(x or "").strip()


def positive(x, width, allow_zero=False):
    try:
        return str(abs(int(x)))
    except (ValueError, TypeError):
        return "0"


def terms(b):
    weights = b.get("weights")
    return dict(
        invoice=label(b.get("invoice")),
        schedule=label(b.get("schedule")),
        revision=positive(b.get("revision"), 19),
        start=str(b.get("start", "")),
        weights=weights if isinstance(weights, list) else [1],
        convention=str(b.get("convention", "none")),
        holidays=[],
        lag=b["lag"] if type(b.get("lag")) is int and 0 <= b["lag"] <= 31 else 0,
    )
