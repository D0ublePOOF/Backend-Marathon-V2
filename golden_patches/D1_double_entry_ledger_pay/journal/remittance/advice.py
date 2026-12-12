"""Match a bank's net deposit advice to the recorded slip, even after a return."""
from errors import Rejected
from . import contract, store


def normalize(raw):
    fields = ("applied", "excess")
    rows = []
    for row in contract.records(raw.get("lines")):
        item = {name: contract.cents(row.get(name)) for name in fields}
        item["ref"] = contract.code(row.get("ref"))
        rows.append(item)
    contract.unique(rows, "ref")
    return {
        "roll": contract.code(raw.get("roll")),
        "advice": contract.code(raw.get("advice")),
        "lines": sorted(rows, key=lambda row: row["ref"]),
    }


def totals(lines):
    return {
        key: str(sum(int(row[key]) for row in lines.values()))
        for key in ("applied", "excess")
    }


def expected(movements):
    result = {}
    for ref, entries in movements.items():
        amounts = [int(row["amount"])
                   for event in entries for row in event["shares"]]
        result[ref] = {
            "ref": ref,
            "applied": str(sum(amounts)),
            "excess": str(sum(int(event["excess"]) for event in entries)),
        }
    return result


def difference(ref, required, received):
    reasons = []
    if required is None:
        reasons.append("unexpected")
    elif received is None:
        reasons.append("missing")
    else:
        for key in ("applied", "excess"):
            if required[key] != received[key]:
                reasons.append(key)
    if not reasons:
        return None
    def figures(row):
        return None if row is None else {key: row[key] for key in ("applied", "excess")}
    return {"ref": ref, "issues": reasons, "expected": figures(required), "actual": figures(received)}


def reconcile(db, raw):
    note = normalize(raw)
    roll = store.load_roll(db, note["roll"])
    ticket = store.encoded([note["roll"], note["advice"]])
    prior = store.load_document(db, "advice", ticket, required=False)
    if prior is not None:
        if prior["request"] != note:
            raise Rejected("CONFLICT")
        return prior["result"]
    wanted = expected(roll["movements"])
    sent = {row["ref"]: row for row in note["lines"]}
    anomalies = []
    for ref in sorted(wanted.keys() | sent.keys()):
        detail = difference(ref, wanted.get(ref), sent.get(ref))
        if detail is not None:
            anomalies.append(detail)
    result = {
        "roll": note["roll"], "advice": note["advice"],
        "state": "exceptions" if anomalies else "matched",
        "expected": totals(wanted), "actual": totals(sent), "differences": anomalies,
    }
    store.deposit(db, "advice", ticket, {"request": note, "result": result})
    return result
