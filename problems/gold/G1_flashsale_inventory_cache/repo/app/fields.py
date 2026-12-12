from app.errors import StockError


def text(body, key):
    value = body.get(key)
    if not isinstance(value, str) or not value.strip():
        raise StockError(422, f"Missing {key}")
    return value


def units(body, key, default=None, minimum=1):
    value = body.get(key, default)
    if type(value) is not int or not minimum <= value <= 2**31 - 1:
        raise StockError(422, f"Invalid {key}")
    return value
