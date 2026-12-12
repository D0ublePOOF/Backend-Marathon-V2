def cumulative_credit(paid, units, returned):
    if units <= 0:
        return 0
    return int(paid) * int(returned) // int(units)

