def translate(packet):
    return [{"sku": row["stock"], "quantity": row["units"]} for row in packet["lines"]]


def receipt(order):
    return {"receipt": order.id, "gross": order.subtotal_cents, "net": order.payable_cents,
            "lines": [{"stock": i.sku, "net": i.allocated_payable_cents} for i in order.items]}

