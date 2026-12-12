from datetime import datetime, timezone


def timestamp(text):
    moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        raise ValueError("offset_required")
    return int(moment.timestamp())


def period_of(text):
    return datetime.fromtimestamp(timestamp(text), timezone.utc).strftime("%Y-%m")
