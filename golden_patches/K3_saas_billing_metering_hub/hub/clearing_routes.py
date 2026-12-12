from collections import defaultdict, deque

from trust_terms import Refusal, decimal, invalid, word


def routes_for(body):
    rows = body.get("routes")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 900:
        invalid()
    routes = {}
    for row in rows:
        if not isinstance(row, dict):
            invalid()
        key = (word(row.get("from")), word(row.get("to")))
        cap = row.get("cap")
        if key in routes:
            invalid()
        routes[key] = cap if cap == "*" else decimal(cap, 30)
    return [{"from": left, "to": right, "cap": routes[left, right]} for left, right in sorted(routes)]


def allowed_groups(routes, outgoing, incoming):
    left = {row["group"] for row in outgoing}
    right = {row["group"] for row in incoming}
    if any(edge["from"] not in left or edge["to"] not in right for edge in routes):
        raise Refusal("clearing_route")


def by_group(terms, allocation, sign):
    groups = {row["invoice"]: row["group"] for row in terms}
    amounts = defaultdict(int)
    for row in allocation:
        amounts[groups[row["invoice"]]] += sign * int(row["minor"])
    return amounts


def can_route(debits, credits, routes):
    total = sum(debits.values())
    if total != sum(credits.values()):
        return False
    source, destination = ("cash",), ("deposit",)
    residual = defaultdict(dict)

    def connect(start, end, amount):
        residual[start][end] = amount
        residual[end][start] = 0

    for group, amount in debits.items():
        connect(source, ("from", group), amount)
    for lane in routes:
        cap = total if lane["cap"] == "*" else int(lane["cap"])
        connect(("from", lane["from"]), ("to", lane["to"]), cap)
    for group, amount in credits.items():
        connect(("to", group), destination, amount)

    sent = 0
    while sent < total:
        parent = {source: None}
        pending = deque([source])
        while pending and destination not in parent:
            start = pending.popleft()
            for end, amount in residual[start].items():
                if amount and end not in parent:
                    parent[end] = start
                    pending.append(end)
        if destination not in parent:
            return False
        amount = total - sent
        node = destination
        while node != source:
            previous = parent[node]
            amount = min(amount, residual[previous][node])
            node = previous
        node = destination
        while node != source:
            previous = parent[node]
            residual[previous][node] -= amount
            residual[node][previous] += amount
            node = previous
        sent += amount
    return True
