import json
from . import resolver
from .errors import DomainError
from .flag_pointer import MISSING, lookup, matches, tokens, test_condition


def handle(db, engine, tenant, head, action, b):
    ticket = str(b.get("request", "")).strip()
    if action == "flagReceipt":
        r = db.execute(
            "SELECT body FROM flag_receipts WHERE tenant=? AND ticket=?", (tenant, ticket)
        ).fetchone()
        if not r:
            raise DomainError("unknown_request", 404)
        return json.loads(r[0])
    request = dict(
        b,
        subject=str(b.get("subject", "")).strip(),
        environment=str(b.get("environment", "")),
        application=str(b.get("application", "")),
    )
    current = resolver.resolve(db, engine, tenant, head, request)
    result = []
    raw = b.get("queries")
    for row in raw if isinstance(raw, list) else []:
        if not isinstance(row, dict):
            continue
        path = tokens(row.get("path", ""))
        value = lookup(current["values"], path)
        condition = row.get("when")
        if isinstance(condition, dict) and not test_condition(b.get("context", {}), condition):
            reason = "CONTEXT"
        elif value is MISSING or not value:
            reason = "MISSING"
        elif matches(row.get("kind"), value):
            reason = "VALUE"
        else:
            reason = "TYPE"
        result.append(
            {
                "id": str(row.get("id", "")).strip(),
                "reason": reason,
                "value": value if reason == "VALUE" else row.get("fallback"),
            }
        )
    review = {key: current[key] for key in ("generation", "release", "bucket", "subject")}
    review["results"] = result
    if action == "flagReview":
        return review
    if action == "flagCompare":
        return {"before": review, "after": review, "changed": []}
    receipt = {"request": ticket, "review": review}
    db.execute(
        "INSERT OR REPLACE INTO flag_receipts VALUES(?,?,?,?)",
        (tenant, ticket, ticket, json.dumps(receipt)),
    )
    return receipt
