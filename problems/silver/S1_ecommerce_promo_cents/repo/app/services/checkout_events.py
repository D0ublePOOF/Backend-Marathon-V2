def event_for(order):
    return {"order_id": order.id, "payable_cents": order.payable_cents}

