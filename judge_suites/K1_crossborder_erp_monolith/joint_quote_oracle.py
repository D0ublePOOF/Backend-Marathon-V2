"""Small-shipment audit using physical piece enumeration and complete cent assignment."""
from fractions import Fraction
from itertools import combinations

from claim_oracle import terminal_vectors


def entire_pennies(value, interests):
    # Check every way to place the spare whole cents, independently of the pricing service.
    # Among equally accurate allocations the earliest printed interest receives the cent.
    keys = sorted(interests)
    total_weight = sum(interests.values())
    exact = [Fraction(value * interests[key], total_weight) for key in keys]
    floors = [int(part) for part in exact]
    alternatives = []
    for seats in combinations(range(len(keys)), value - sum(floors)):
        paid = [floor + int(i in seats) for i, floor in enumerate(floors)]
        error = sum(abs(part - amount) for part, amount in zip(exact, paid))
        alternatives.append((error, tuple(-n for n in paid), paid))
    return dict(zip(keys, min(alternatives)[2]))


def physical_loss(ticket, offset, count):
    _, qty, price = ticket
    unit = Fraction(price, qty)
    return round(unit * (offset + count)) - round(unit * offset)


def expected_quote(members, sheets, cut, receipts, paid, *, events=(), vectors=None):
    interests = {}
    physical = {}
    for m in members:
        name = m["claim"]
        for row in sheets[name]["lines"]:
            lot = tuple(row["lot"])
            physical[lot] = row
            interests.setdefault(lot, {})[(name, row["line"])] = m["weight"]
    lots = sorted(physical)
    if vectors is None:
        vectors = terminal_vectors(events, lots)

    spans = {}
    for lot in lots:
        row = physical[lot]
        for marked in range(row["units"] + 1):
            loss = physical_loss(receipts[row["ticket"]], row["offset"], marked)
            spans[lot, marked] = entire_pennies(loss, interests[lot])

    choices = []
    for counts in vectors:
        rows = {}
        for lot, marked in zip(lots, counts):
            for (claim, line), gross in spans[lot, marked].items():
                rows[claim, line] = {"claim":claim, "line":line, "marked":marked, "gross":gross, "covered":0}
        disbursed = {}
        for m in members:
            claim = m["claim"]
            for cover in sheets[claim]["covers"]:
                voucher = cover["voucher"]
                for line in cover["lines"]:
                    row = rows[claim, line]
                    amount = min(row["gross"] - row["covered"], paid.get(voucher, 0) - disbursed.get(voucher, 0))
                    row["covered"] += amount
                    disbursed[voucher] = disbursed.get(voucher, 0) + amount
        printed = []
        total = 0
        for key in sorted(rows):
            row = rows[key]
            net = row["gross"] - row["covered"]
            total += net
            printed.append({**row, "gross":str(row["gross"]), "covered":str(row["covered"]), "net":str(net)})
        choices.append((total, counts, printed))
    low = min(choices, key=lambda choice: (choice[0], choice[1]))
    high = min(choices, key=lambda choice: (-choice[0], choice[1]))
    return {"cut":cut, "low":str(low[0]), "high":str(high[0]), "lower":low[2], "upper":high[2]}
