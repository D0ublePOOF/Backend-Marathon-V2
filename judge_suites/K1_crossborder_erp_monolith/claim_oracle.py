"""Enumerate small consignments as individual marked or unmarked physical goods."""
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product

from claim_fixture import amount, quotation


@lru_cache(maxsize=None)
def draws(goods, units, low, high):
    """Each indexed piece can enter this draw once. Coalesce identical colour compositions."""
    choices = set()
    for positions in combinations(range(len(goods)), units):
        taken = tuple(goods[i] for i in positions)
        if low <= sum(taken) <= high:
            rest = tuple(piece for i, piece in enumerate(goods) if i not in positions)
            choices.add((taken, rest))
    return tuple(sorted(choices))


def choose(goods, instruction):
    n = instruction["units"]
    low, high = instruction.get("marked", (0, n))
    return draws(goods, n, low, high)


def pack_outcomes(pool, instructions):
    if not instructions:
        if not pool:
            yield ()
        return
    for packed, rest in choose(pool, instructions[0]):
        for tail in pack_outcomes(rest, instructions[1:]):
            yield (packed, *tail)


def terminal_vectors(events, selected):
    all_lots = set()
    for event in events:
        rows = [event["output"]] if event["kind"] == "receipt" else event["inputs"] + event["outputs"]
        all_lots.update(tuple(entry["lot"]) for entry in rows)
    slots = {lot: i for i, lot in enumerate(sorted(all_lots))}
    states = {tuple(() for _ in slots)}
    for event in events:
        next_states = set()
        if event["kind"] == "receipt":
            entry = event["output"]
            low, high = entry.get("marked", (0, entry["units"]))
            i = slots[tuple(entry["lot"])]
            for state in states:
                for count in range(low, high + 1):
                    put = list(state)
                    goods = (0,) * (entry["units"] - count) + (1,) * count
                    put[i] = tuple(sorted(state[i] + goods))
                    next_states.add(tuple(put))
        else:
            inputs, outputs = event["inputs"], event["outputs"]
            for state in states:
                choices = [choose(state[slots[tuple(entry["lot"])]], entry) for entry in inputs]
                for loads in product(*choices):
                    awaiting = list(state)
                    mixed = []
                    for entry, (taken, left) in zip(inputs, loads):
                        awaiting[slots[tuple(entry["lot"])]] = left
                        mixed.extend(taken)
                    bins = [*outputs, event.get("loss", {"units": 0})]
                    for packed in pack_outcomes(tuple(sorted(mixed)), bins):
                        delivered = awaiting[:]
                        for dest, goods in zip(outputs, packed):
                            i = slots[tuple(dest["lot"])]
                            delivered[i] = tuple(sorted(delivered[i] + goods))
                        next_states.add(tuple(delivered))
        states = next_states
    return {tuple(sum(state[slots[tuple(lot)]]) for lot in selected) for state in states}


def quote_events(claim, version, cut, submitted, events, prices, paid):
    lines = sorted(submitted["lines"], key=lambda line: line["line"])
    vectors = terminal_vectors(events, [line["lot"] for line in lines])
    choices = []
    for vector in vectors:
        gross = {}
        for row, k in zip(lines, vector):
            qty, total = prices[row["ticket"]]
            prefix = Fraction(total, qty)
            gross[row["line"]] = round(prefix * (row["offset"] + k)) - round(prefix * row["offset"])
        uncovered = gross.copy()
        for instrument in submitted["covers"]:
            left = paid.get(instrument["voucher"], 0)
            for line in instrument["lines"]:
                used = min(left, uncovered[line])
                uncovered[line] -= used
                left -= used
        rows = [amount(row["line"], k, gross[row["line"]], gross[row["line"]] - uncovered[row["line"]])
                for row, k in zip(lines, vector)]
        choices.append((sum(uncovered.values()), vector, rows))
    lower = min(choices, key=lambda item: (item[0], item[1]))[2]
    upper = min(choices, key=lambda item: (-item[0], item[1]))[2]
    return quotation(claim, version, cut, lower, upper)

