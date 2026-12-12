import re

from app.pricing.allocation_remainders import remainder_order

def allocate_line_payables(subtotals, payable):
    gross = sum(subtotals)
    if not gross or payable <= 0:
        return [0] * len(subtotals)
    shares = [part * payable // gross for part in subtotals]
    remainder = int(payable) - sum(shares)
    for index in remainder_order(subtotals, payable)[:remainder]:
        shares[index] += 1
    return shares

def tender_balances(order, rows, *, legacy):
    if not isinstance(rows, list) or not rows:
        raise ValueError("missing channels")
    label, units = ("register", "parts") if legacy else ("name", "weight")
    names, weights = [], []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get(label), str):
            raise ValueError("invalid channel")
        name = row[label].strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name) or name.lower() in seen:
            raise ValueError("invalid channel")
        seen.add(name.lower())
        weight = row.get(units)
        if legacy:
            if not isinstance(weight, str) or not re.fullmatch(r"[0-9]+", weight):
                raise ValueError("invalid ratio")
            weight = int(weight)
        if type(weight) is not int or not 0 <= weight <= (1 << 63) - 1:
            raise ValueError("invalid ratio")
        names.append(name)
        weights.append(weight)
    if not any(weights):
        raise ValueError("empty distribution")
    balance = order.payable_cents - order.refunded_cents
    return balance, names, allocate_line_payables(weights, balance)
