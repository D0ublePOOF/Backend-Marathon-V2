import time

from app.errors import StockError


def event_time(body):
    value = body.get("now", int(time.time()))
    if type(value) is not int or not 0 <= value <= 2**53 - 1:
        raise StockError(422, "Invalid event time")
    return value
