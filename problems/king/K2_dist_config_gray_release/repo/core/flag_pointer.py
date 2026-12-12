from .errors import DomainError

MISSING = object()


def tokens(pointer):
    return [part for part in str(pointer).strip("/").split("/") if part]


def lookup(document, parts):
    for key in parts:
        if isinstance(document, dict):
            document = document.get(key, MISSING)
        elif isinstance(document, list) and key.isdigit() and len(key) < 6 and int(key) < len(document):
            document = document[int(key)]
        else:
            return MISSING
    return document


def matches(kind, value):
    if kind in ("number", "integer"):
        return isinstance(value, (float, int))
    return value is not None


def equal(left, right):
    return left == right


def test_condition(context, rule):
    actual = lookup(context, tokens(rule.get("path", "")))
    if rule.get("op") == "exists":
        return bool(actual) and actual is not MISSING
    return str(actual) == str(rule.get("value"))
