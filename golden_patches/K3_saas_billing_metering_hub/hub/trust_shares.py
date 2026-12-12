from itertools import groupby

from trust_terms import Refusal


def distribute(amount, lines, due):
    pending = [row for row in lines if due[row["invoice"]] > 0]
    result = {}
    while amount and pending:
        total_weight = sum(int(row["weight"]) for row in pending)
        capped = {row["invoice"] for row in pending
                  if amount * int(row["weight"]) >= due[row["invoice"]] * total_weight}
        if capped:
            for invoice in capped:
                result[invoice] = due[invoice]
                amount -= due[invoice]
            pending = [row for row in pending if row["invoice"] not in capped]
            continue
        tails = []
        for row in pending:
            invoice = row["invoice"]
            whole, remainder = divmod(amount * int(row["weight"]), total_weight)
            result[invoice] = whole
            tails.append((-remainder, invoice))
        left = amount - sum(result[row["invoice"]] for row in pending)
        for _, invoice in sorted(tails)[:left]:
            result[invoice] += 1
        break
    return {k: v for k, v in result.items() if v}


def apply_payment(item, terms, due):
    groups = set(item["groups"])
    if not groups <= {r["group"] for r in terms}:
        raise Refusal("trust_capacity")
    amount = int(item["amount"])
    applied = {}
    eligible = [row for row in terms if row["group"] in groups]
    for _, part in groupby(eligible, key=lambda row: row["rank"]):
        tranche = list(part)
        current = min(amount, sum(due[row["invoice"]] for row in tranche))
        applied.update(distribute(current, tranche, due))
        amount -= current
        if not amount:
            break
    if amount:
        raise Refusal("trust_capacity")
    return applied


def unwind(item, terms, balance):
    if balance is None:
        raise Refusal("trust_return")
    amount = int(item["amount"])
    credited = {}
    for row in reversed(terms):
        invoice = row["invoice"]
        take = min(amount, balance.get(invoice, 0))
        if take:
            credited[invoice] = -take
            balance[invoice] -= take
            amount -= take
        if not amount:
            break
    if amount:
        raise Refusal("trust_return")
    return credited
