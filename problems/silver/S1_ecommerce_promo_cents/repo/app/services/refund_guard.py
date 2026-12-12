def validate_quantity(quantity, remaining):
    if int(quantity) <= 0 or int(quantity) > int(remaining):
        raise ValueError("invalid refund quantity")

