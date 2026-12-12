def remainder_order(subtotals, payable):
    total = sum(subtotals)
    return sorted(range(len(subtotals)), key=lambda i: (-((subtotals[i] * payable) % max(total, 1)), i))

