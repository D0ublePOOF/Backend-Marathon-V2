"""Bounded observations shared by pytest and the other Python-based judge runners."""

import json
from fractions import Fraction


MARKER = "ARENA_COMPARISON "


def scalar(value):
    if value is None or type(value) is bool:
        return {"kind": "literal", "value": value}
    if type(value) in (int, float) and len(str(value)) <= 36:
        return {"kind": "number", "value": str(value)}
    if type(value) is Fraction and max(value.numerator.bit_length(), value.denominator.bit_length()) <= 128:
        return {"kind": "rational", "value": str(value)}
    if isinstance(value, str):
        return {"kind": "text", "value": value if len(value) <= 80 else None}
    if isinstance(value, (list, tuple, dict, set, frozenset)):
        return {"kind": "mapping" if isinstance(value, dict) else "sequence", "size": len(value)}
    return {"kind": "object"}


def difference(left, right, field="", depth=0, path=()):
    if depth < 8 and isinstance(left, dict) and isinstance(right, dict):
        if left.keys() != right.keys():
            return {"kind": "fields", "path": path, "left": len(left), "right": len(right),
                    "left_only": [k for k in left if isinstance(k, str) and k not in right and len(k) <= 60][:5],
                    "right_only": [k for k in right if isinstance(k, str) and k not in left and len(k) <= 60][:5]}
        for key in left:
            if left[key] != right[key]:
                name = key if isinstance(key, str) and len(key) <= 60 else ""
                return difference(left[key], right[key], name or field, depth + 1, (*path, name))
    elif depth < 8 and isinstance(left, (tuple, list)) and isinstance(right, (tuple, list)) and len(left) == len(right):
        for i, (a, b) in enumerate(zip(left, right)):
            if a != b:
                return difference(a, b, field, depth + 1, (*path, i))
    return {"kind": "values", "field": field, "path": path, "left": scalar(left), "right": scalar(right)}


def comparison_detail(op, left, right, expected_side, path, operation, scope):
    if not operation:
        operation = next((scope[k] for k in ("action", "operation", "op")
                          if isinstance(scope.get(k), str) and len(scope[k]) <= 60), "")
    # Shared comparison helpers can supply the position that the caller is checking.
    # The public renderer still checks every field name against the published contract.
    prefix = scope.get("public_path", ())
    if not isinstance(prefix, (list, tuple)) or len(prefix) > 8 or not all(
        (type(key) is int and 0 <= key < 10000) or (isinstance(key, str) and 0 < len(key) <= 60)
        for key in prefix
    ):
        prefix = ()
    observation = difference(left, right, path=(*prefix, *path))
    if all(isinstance(v, tuple) and len(v) == 2 and type(v[0]) is int and 100 <= v[0] <= 599
           and isinstance(v[1], (dict, list)) for v in (left, right)):
        observation["http_response"] = True
    payload = {"op": op, "observation": observation, "expected_side": expected_side, "operation": operation}
    return MARKER + json.dumps(payload, ensure_ascii=True, separators=(",", ":"))


def comparison_event(detail):
    if not isinstance(detail, str):
        return None
    # pytest can append an explanation after the explicit assertion message.
    # Stream only our bounded structured data; discard the runner's raw repr.
    detail = detail.strip().removeprefix(":").lstrip().removeprefix("AssertionError:").lstrip()
    if not detail.startswith(MARKER):
        return None
    try:
        data, _ = json.JSONDecoder().raw_decode(detail[len(MARKER):len(MARKER) + 8192])
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("observation"), dict):
        return None
    return {k: data[k] for k in ("observation", "expected_side", "op", "operation") if k in data}
