def nonblank(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing " + label)
    return value


def prepare_dispatch(body):
    reference = nonblank(body.get("reference"), "dispatch reference")
    revision = body.get("expected_revision")
    if type(revision) is not int or not 1 <= revision <= 2**63 - 1:
        raise ValueError("Invalid case revision")
    entries = body.get("decisions")
    if not isinstance(entries, list) or not 1 <= len(entries) <= 32:
        raise ValueError("Invalid number of signatures")
    decisions = []
    for value in entries:
        if not isinstance(value, dict):
            raise ValueError("Invalid signature")
        signer = nonblank(value.get("approver"), "signer")
        outcome = value.get("decision")
        if outcome not in ("approve", "reject"):
            raise ValueError("Unknown decision")
        note = value.get("comment", "")
        if not isinstance(note, str):
            raise ValueError("Invalid signature comment")
        decisions.append({"approver": signer, "decision": outcome, "comment": note})
    return {"reference": reference, "expected_revision": revision, "decisions": decisions}
