def totals(order):
    return {"subtotal": order.subtotal_cents, "discount": order.discount_cents, "payable": order.payable_cents}

