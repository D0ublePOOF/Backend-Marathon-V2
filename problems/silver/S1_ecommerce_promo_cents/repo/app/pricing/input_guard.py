def checked_int(value) -> int:
    number = int(value)
    if number < 0:
        raise ValueError("amount must be non-negative")
    return number

