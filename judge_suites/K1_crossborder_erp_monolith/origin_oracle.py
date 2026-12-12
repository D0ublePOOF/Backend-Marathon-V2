"""Small physical inventory oracle for origin specimens. All allocations use whole pieces."""
from itertools import product


def possibilities(events, selected):
    names = set()
    for event in events:
        rows = [event["output"]] if event["kind"] == "receipt" else event["inputs"] + event["outputs"]
        names.update(tuple(row["lot"]) for row in rows)
    index = {lot: i for i, lot in enumerate(sorted(names))}
    available = [0] * len(index)
    states = {(0,) * len(index)}
    seen = set()
    for event in events:
        if event["kind"] == "receipt":
            row = event["output"]
            lot = tuple(row["lot"])
            seen.add(lot)
            i = index[lot]
            available[i] += row["units"]
            lo, hi = row.get("marked", (0, row["units"]))
            expanded = set()
            for state in states:
                for count in range(lo, hi + 1):
                    items = list(state)
                    items[i] += count
                    expanded.add(tuple(items))
            states = expanded
            continue

        inputs = event["inputs"]
        outputs = event["outputs"]
        loss = event.get("loss", {"units": 0})
        if any(available[index[tuple(r["lot"])]] < r["units"] for r in inputs):
            return None
        distributions = {}
        for packed in product(*(range(r.get("marked", (0, r["units"]))[0],
                                      r.get("marked", (0, r["units"]))[1] + 1)
                                for r in [*outputs, loss])):
            distributions.setdefault(sum(packed), []).append(packed[:-1])
        next_states = set()
        for state in states:
            choices = []
            for row in inputs:
                i = index[tuple(row["lot"])]
                count = row["units"]
                low, high = row.get("marked", (0, count))
                other = available[i] - state[i]
                choices.append(range(max(low, count - other), min(high, state[i]) + 1))
            for taken in product(*choices):
                remain = list(state)
                for row, count in zip(inputs, taken):
                    remain[index[tuple(row["lot"])]] -= count
                for shipped in distributions.get(sum(taken), ()):
                    after = remain[:]
                    for row, count in zip(outputs, shipped):
                        after[index[tuple(row["lot"])]] += count
                    next_states.add(tuple(after))
        for row in inputs:
            available[index[tuple(row["lot"])]] -= row["units"]
        for row in outputs:
            lot = tuple(row["lot"])
            seen.add(lot)
            available[index[lot]] += row["units"]
        states = next_states
    if not states:
        return None
    cells = [index[tuple(lot)] for lot in selected]
    if not all(tuple(lot) in seen for lot in selected):
        raise KeyError("unknown lot")
    totals = {sum(state[i] for i in cells) for state in states}
    return sum(available[i] for i in cells), min(totals), max(totals)
