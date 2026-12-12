def validate_items(items):
    if not items:
        raise ValueError("cart cannot be empty")
    for entry in items:
        if int(entry.get("quantity", 0)) <= 0:
            raise ValueError("quantity must be positive")

