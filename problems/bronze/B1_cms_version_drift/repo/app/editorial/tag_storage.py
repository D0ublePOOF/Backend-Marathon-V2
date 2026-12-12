from collections.abc import Iterable


def encode_tags(tags) -> str:
    if tags is None:
        return ""
    values = tags.split(",") if isinstance(tags, str) else tags
    if not isinstance(values, Iterable) or isinstance(values, dict):
        raise ValueError("invalid_tags")
    return ",".join(part for raw in values if (part := str(raw).strip()))


def decode_tags(payload: str | None) -> list[str]:
    return [tag for raw in (payload or "").split(",") if (tag := raw.strip())]
