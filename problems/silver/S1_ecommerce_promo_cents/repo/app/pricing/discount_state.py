def apply_percent(balance: int, discount: int) -> int:
    return max(0, int(balance) - int(discount))

