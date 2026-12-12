def allocate_line_payables(subtotals, payable):
    gross = sum(subtotals)
    if not gross or payable <= 0:
        return [0] * len(subtotals)
    shares = [part * payable // gross for part in subtotals]
    return shares

def tender_balances(order, rows, *, legacy):
    label, units = ("register", "parts") if legacy else ("name", "weight")
    names = [row[label].strip() for row in rows]
    weights = [int(row[units]) for row in rows]
    balance = order.payable_cents
    return balance, names, allocate_line_payables(weights, balance)
