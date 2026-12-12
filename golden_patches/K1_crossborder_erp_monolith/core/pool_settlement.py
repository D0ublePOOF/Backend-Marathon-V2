"""Allocate physical loss to its holders before applying shared bank vouchers."""
from .lot_layers import rounded


def portions(total, holders):
    weight_sum = sum(weight for _, weight in holders)
    by_line = {}
    fractions = []
    for key, weight in holders:
        whole, rest = divmod(total * weight, weight_sum)
        by_line[key] = whole
        fractions.append((-rest, key))
    pennies = total - sum(by_line.values())
    for _, key in sorted(fractions)[:pennies]:
        by_line[key] += 1
    return by_line


def tables(prices, owners):
    # Every endpoint reuses the same set of possible prefix losses for each physical lot.
    values = []
    for (price, quantity, offset, size), holders in zip(prices, owners):
        start = rounded(price * offset, quantity)
        values.append([portions(rounded(price * (offset + k), quantity) - start, holders)
                       for k in range(size + 1)])
    return values


def bill(vector, values, policies, faces):
    gross = {}
    marked = {}
    for count, lot in zip(vector, values):
        shares = lot[count]
        gross.update(shares)
        marked.update(dict.fromkeys(shares, count))
    net = gross.copy()
    remaining = faces.copy()
    for voucher, targets in policies:
        left = remaining.get(voucher, 0)
        for key in targets:
            if not left:
                break
            covered = min(left, net[key])
            left -= covered
            net[key] -= covered
        remaining[voucher] = left
    return sum(net.values()), marked, gross, net


def rows(result):
    _, marked, gross, net = result
    return [{"claim": claim, "line": line, "marked": marked[claim, line],
             "gross": str(gross[claim, line]), "covered": str(gross[claim, line] - net[claim, line]),
             "net": str(net[claim, line])} for claim, line in sorted(gross)]


def price(prices, owners, policies, faces, vectors):
    values = tables(prices, owners)
    low_key = high_key = None
    lower = upper = None
    for vector in vectors:
        current = bill(vector, values, policies, faces)
        total = current[0]
        if low_key is None or (total, vector) < low_key:
            low_key, lower = (total, vector), current
        if high_key is None or (-total, vector) < high_key:
            high_key, upper = (-total, vector), current
    return {"low": str(lower[0]), "high": str(upper[0]), "lower": rows(lower), "upper": rows(upper)}
