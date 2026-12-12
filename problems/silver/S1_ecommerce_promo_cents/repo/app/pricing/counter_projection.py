def project(order):
    return [{"stock": item.sku, "net": item.allocated_payable_cents} for item in order.items]

