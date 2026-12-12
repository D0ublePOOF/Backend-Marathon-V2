def outstanding(order):
    return int(order.payable_cents) - int(order.refunded_cents)

