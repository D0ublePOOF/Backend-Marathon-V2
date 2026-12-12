def roster(values):
    if not isinstance(values, list) or not values:
        raise ValueError("Each step needs a reviewer")
    result = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("A reviewer code is missing")
        if value not in result:
            result.append(value)
    return result
