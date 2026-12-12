MAX_TIME = 9_223_372_036_854_775_807
MAX_DURATION = 3_600_000


def read(value):
    return int(value)


def expiry(now, duration):
    return min(MAX_TIME, now + duration)
