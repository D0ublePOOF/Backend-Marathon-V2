def _positive_edition(value, name):
    if type(value) is not int or not 1 <= value <= (1 << 63) - 1:
        raise ValueError("Invalid " + name)
    return value


def _entry(row, prior, current, references):
    if not isinstance(row, dict):
        raise ValueError("Invalid dispatch line")
    label = row.get("reference")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("Dispatch line has no reference")
    if label in references:
        raise ValueError("Duplicate reference in dispatch history")
    revision = _positive_edition(row.get("revision"), "dispatch revision")
    if revision <= prior or revision > current:
        raise ValueError("Dispatch revisions are inconsistent")
    count = row.get("decision_count")
    if type(count) is not int or not 1 <= count <= 32:
        raise ValueError("Invalid signature count")
    references.add(label)
    return {"reference": label, "revision": revision, "decision_count": count}


def dispatch_report(body):
    serial = _positive_edition(body.get("serial"), "serial")
    revision = _positive_edition(body.get("revision"), "revision")
    source = body.get("dispatches")
    if not isinstance(source, list):
        raise ValueError("Dispatch sheet has no lines")
    items = []
    references = set()
    previous = 1
    for raw in source:
        row = _entry(raw, previous, revision, references)
        items.append(row)
        previous = row["revision"]
    return {"serial": serial, "revision": revision, "dispatches": items}
