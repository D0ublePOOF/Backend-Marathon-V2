import re
from core.errors import DomainError

MAX_TIME = 9_223_372_036_854_775_807
MAX_DURATION = 3_600_000
DECIMAL = re.compile(r"0|[1-9][0-9]{0,18}")


def read(value):
    if not isinstance(value, str) or DECIMAL.fullmatch(value) is None:
        raise DomainError("invalid_schedule_time", 422)
    tick = int(value)
    if tick > MAX_TIME:
        raise DomainError("invalid_schedule_time", 422)
    return tick


def expiry(now, duration):
    if not 1 <= duration <= MAX_DURATION or now > MAX_TIME - duration:
        raise DomainError("invalid_schedule_time", 422)
    return now + duration
