PRICE_FIELDS = {"cents", "balance"}


def emit(value):
    if isinstance(value, list):
        return [emit(item) for item in value]
    if isinstance(value, dict):
        return {key: str(item) if key in PRICE_FIELDS and type(item) is int else emit(item)
                for key, item in value.items()}
    return value
