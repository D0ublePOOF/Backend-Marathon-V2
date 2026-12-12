def created(order):
    return {"kind": "order.created", "id": int(order.id)}

