from collections import defaultdict
from errors import Rejected


def split(amount, bills, balances):
    """Fill priority classes in order. All quotients use integer minor units."""
    by_rank = defaultdict(list)
    for bill in bills:
        if balances[bill["id"]] < int(bill["face"]):
            by_rank[bill["rank"]].append(bill)
    result = {}
    for rank in sorted(by_rank):
        group = by_rank[rank]
        caps = {b["id"]: int(b["face"]) - balances[b["id"]] for b in group}
        budget = min(amount, sum(caps.values()))
        if budget:
            for key, part in by_weight(budget, group, caps).items():
                if part:
                    result[key] = part
            amount -= budget
        if amount == 0:
            break
    return result, amount


def by_weight(budget, bills, capacities):
    active = {b["id"]: b["weight"] for b in bills}
    result = {key: 0 for key in active}
    while active and budget:
        total_weight = sum(active.values())
        full = [key for key, weight in active.items()
                if capacities[key] * total_weight <= budget * weight]
        if full:
            for key in full:
                result[key] = capacities[key]
                budget -= result[key]
                del active[key]
            continue
        remainders = []
        undistributed = budget
        for key, weight in active.items():
            whole, rem = divmod(budget * weight, total_weight)
            result[key] = whole
            undistributed -= whole
            remainders.append((-rem, key))
        for _, key in sorted(remainders)[:undistributed]:
            result[key] += 1
        break
    return result


class Allocation:
    def __init__(self, mandate, routes):
        self.plan = mandate
        self.routes = {row["payer"]: row["pool"] for row in routes}
        self.pools = defaultdict(list)
        self.balances = {}
        for bill in mandate["bills"]:
            self.pools[bill["pool"]].append(bill)
            self.balances[bill["id"]] = 0
        self.moves = {}
        self.originals = {}
        self.returned = set()
        self.excess = 0

    def post(self, event):
        amount = int(event["principal"])
        pool = self.routes.get(event["from"])
        shares, residue = split(amount, self.pools.get(pool, []), self.balances)
        for key, value in shares.items():
            self.balances[key] += value
        self.excess += residue
        self.originals[event["ref"]] = event
        self.moves[event["ref"]] = [movement(event, shares, residue, 1)]

    def reverse(self, event):
        origin = event["origin"]
        base = self.originals.get(origin)
        if base is None or origin in self.returned:
            raise Rejected("RECONCILE")
        if any(base[key] != event[key] for key in ("from", "to", "principal")):
            raise Rejected("RECONCILE")
        original = self.moves[origin][0]
        parts = {row["bill"]: int(row["amount"]) for row in original["shares"]}
        for bill, value in parts.items():
            self.balances[bill] -= value
        residue = int(original["excess"])
        self.excess -= residue
        self.moves[origin].append(movement(event, parts, residue, -1))
        self.returned.add(origin)

    def statement(self, request, revision):
        bills = []
        for bill in self.plan["bills"]:
            paid = self.balances[bill["id"]]
            bills.append({"id": bill["id"], "face": bill["face"], "paid": str(paid),
                          "open": str(int(bill["face"]) - paid)})
        return {
            "roll": request["roll"], "parent": request["parent"],
            "plan": request["plan"], "merchant": self.plan["merchant"],
            "revision": revision, "bills": bills, "receipts": len(self.originals),
            "held": len(self.originals) - len(self.returned),
            "applied": str(sum(self.balances.values())), "excess": str(self.excess),
        }


def movement(event, parts, residue, sign):
    return {
        "rev": event["rev"], "ref": event["ref"], "kind": event["kind"],
        "principal": str(sign * int(event["principal"])), "excess": str(sign * residue),
        "shares": [{"bill": key, "amount": str(sign * parts[key])} for key in sorted(parts)],
    }
