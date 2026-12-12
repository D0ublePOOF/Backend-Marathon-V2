from .refund_math import cumulative_credit

def next_credit(paid, units, already_returned, quantity):
    return cumulative_credit(paid, units, already_returned + quantity) - cumulative_credit(paid, units, already_returned)

