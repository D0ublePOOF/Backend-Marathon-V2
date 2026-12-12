def payable(subtotal, discount):
    return max(0, int(subtotal) - int(discount))

