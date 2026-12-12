import re
from .errors import DomainError

MISSING = object()


def tokens(pointer):
    if (
        not isinstance(pointer, str)
        or (pointer and not pointer.startswith("/"))
        or re.search(r"~(?![01])", pointer)
    ):
        raise DomainError("flag_packet", 422)
    return (
        [part.replace("~1", "/").replace("~0", "~") for part in pointer[1:].split("/")] if pointer else []
    )


def lookup(document, parts):
    for part in parts:
        if isinstance(document, dict) and part in document:
            document = document[part]
        elif isinstance(document, list) and re.fullmatch(r"0|[1-9][0-9]*", part):
            if len(part) > len(str(len(document))) or int(part) >= len(document):
                return MISSING
            document = document[int(part)]
        else:
            return MISSING
    return document


def matches(kind, value):
    if kind == "number":
        return type(value) in (float, int)
    return type(value) is {
        "boolean": bool,
        "integer": int,
        "string": str,
        "object": dict,
        "array": list,
        "null": type(None),
    }.get(kind)


def equal(left, right):
    if type(left) in (float, int) and type(right) in (float, int):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, list):
        return len(left) == len(right) and all(equal(a, b) for a, b in zip(left, right))
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(equal(left[k], right[k]) for k in left)
    return left == right


def test_condition(context, rule):
    op = rule["op"]
    field = lookup(context, tokens(rule["path"]))
    if op == "exists":
        return field is not MISSING
    if field is MISSING:
        return False
    wanted = rule["value"]
    if op == "eq":
        return equal(field, wanted)
    if op == "oneOf":
        return any(equal(field, v) for v in wanted)
    if op == "prefix":
        return isinstance(field, str) and field.startswith(wanted)
    if op == "contains":
        return isinstance(field, list) and any(equal(v, wanted) for v in field)
    return matches("number", field) and field >= wanted
