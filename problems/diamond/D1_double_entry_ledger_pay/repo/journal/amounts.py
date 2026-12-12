from errors import Rejected

LIMIT = 999_999_999_999_999_999
def cents(raw):
    if not isinstance(raw, str) or not raw.isascii() or not raw.isdecimal():
        raise Rejected("INVALID")
    value = int(raw)
    if value < 0 or value > LIMIT:
        raise Rejected("INVALID")
    return value
