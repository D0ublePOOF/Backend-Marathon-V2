ANSWERS = {"file": "approve", "return": "reject"}


def from_desk(body):
    slips = body.get("slips")
    if not isinstance(slips, list):
        raise ValueError("Expected slips")
    marks = []
    for row in slips:
        if not isinstance(row, dict):
            raise ValueError("Invalid slip")
        mark = row.get("mark")
        answer = ANSWERS.get(mark.lower()) if isinstance(mark, str) else None
        if answer is None:
            raise ValueError("Unknown mark")
        marks.append({"approver": row.get("by"), "decision": answer, "comment": row.get("stamp", "")})
    return {"reference": body.get("bag"), "expected_revision": body.get("serial"), "decisions": marks}
