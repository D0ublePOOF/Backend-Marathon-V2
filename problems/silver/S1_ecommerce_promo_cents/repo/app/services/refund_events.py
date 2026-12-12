def event_for(order_id, sku, amount):
    return {"order_id": order_id, "sku": sku, "refund_cents": amount}

