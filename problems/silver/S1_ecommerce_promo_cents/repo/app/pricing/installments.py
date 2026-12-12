def return_amount(paid, units, already_returned, prior_credit, quantity):
    unit_credit = paid // units
    return unit_credit * quantity
