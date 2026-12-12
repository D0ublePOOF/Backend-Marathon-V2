from ..errors import DomainError
from ..values import amount


def rows(body):
    data = body.get("dispatches")
    if not isinstance(data, list) or not 1 <= len(data) <= 100:
        raise DomainError("invalid_closeout_rows", 422)
    seen = set()
    result = []
    for item in data:
        if not isinstance(item, dict):
            raise DomainError("invalid_closeout_row", 422)
        ref, dest = item.get("return_ref"), item.get("destination")
        if not isinstance(ref, str) or not ref or not isinstance(dest, str) or not dest or ref in seen:
            raise DomainError("invalid_closeout_row", 422)
        seen.add(ref)
        result.append((ref, dest, amount(item.get("rate"), fractional=True)))
    return result
