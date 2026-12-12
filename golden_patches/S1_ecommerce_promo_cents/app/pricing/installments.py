from app.pricing.refund_delta import next_credit

def return_amount(paid, units, already_returned, prior_credit, quantity):
    return next_credit(paid, units, already_returned, quantity)
