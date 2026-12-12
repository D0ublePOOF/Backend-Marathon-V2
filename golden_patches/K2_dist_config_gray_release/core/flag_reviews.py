import json
from . import plans, resolver
from .errors import DomainError
from .flag_pointer import MISSING, equal, lookup, matches, test_condition, tokens

KINDS = {"string", "boolean", "integer", "number", "object", "array", "null"}


def name(value):
    if not isinstance(value, str) or not value.strip() or len(value.encode("utf8")) > 192:
        raise DomainError("flag_packet", 422)
    return value


def generation(value):
    if type(value) is not int or not 0 <= value <= 9007199254740991:
        raise DomainError("flag_packet", 422)
    return value


def validate(b):
    context = b.get("context", {})
    rows = b.get("queries")
    if not isinstance(context, dict) or not isinstance(rows, list) or not 1 <= len(rows) <= 32:
        raise DomainError("flag_packet", 422)
    ids = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - {"id", "path", "kind", "fallback", "when"}:
            raise DomainError("flag_packet", 422)
        key = name(row.get("id"))
        kind = row.get("kind")
        if (
            key in ids
            or not isinstance(kind, str)
            or kind not in KINDS
            or "fallback" not in row
            or not matches(kind, row["fallback"])
        ):
            raise DomainError("flag_packet", 422)
        ids.add(key)
        tokens(row.get("path"))
        if "when" in row:
            rule = row["when"]
            if not isinstance(rule, dict) or not isinstance(rule.get("op"), str):
                raise DomainError("flag_packet", 422)
            op = rule["op"]
            if op not in ("exists", "eq", "oneOf", "prefix", "contains", "gte") or set(rule) != (
                {"path", "op"} if op == "exists" else {"path", "op", "value"}
            ):
                raise DomainError("flag_packet", 422)
            tokens(rule["path"])
            arg = rule.get("value")
            if (
                (op == "oneOf" and not isinstance(arg, list))
                or (op == "prefix" and not isinstance(arg, str))
                or (op == "gte" and not matches("number", arg))
            ):
                raise DomainError("flag_packet", 422)
    return dict(
        target=generation(b.get("target")),
        subject=name(b.get("subject")),
        application=name(b.get("application")),
        environment=name(b.get("environment")),
        context=context,
        queries=rows,
    )


def review(db, engine, tenant, request, target):
    state = resolver.resolve(db, engine, tenant, plans.at(db, tenant, target), request)
    answers = []
    for row in request["queries"]:
        value = lookup(state["values"], tokens(row["path"]))
        if "when" in row and not test_condition(request["context"], row["when"]):
            reason = "CONTEXT"
        elif value is MISSING:
            reason = "MISSING"
        elif not matches(row["kind"], value):
            reason = "TYPE"
        else:
            reason = "VALUE"
        answers.append(
            dict(id=row["id"], reason=reason, value=value if reason == "VALUE" else row["fallback"])
        )
    return {key: state[key] for key in ("subject", "generation", "release", "bucket")} | {
        "results": answers
    }


def handle(db, engine, tenant, head, action, b):
    if action in ("flagFreeze", "flagReceipt"):
        ticket = name(b.get("request"))
        old = db.execute(
            "SELECT signature,body FROM flag_receipts WHERE tenant=? AND ticket=?", (tenant, ticket)
        ).fetchone()
        if action == "flagReceipt":
            if not old:
                raise DomainError("flag_receipt", 404)
            return json.loads(old["body"])
    request = validate(b)
    if action == "flagFreeze":
        signature = json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        if old:
            if old["signature"] != signature:
                raise DomainError("flag_conflict", 409)
            return json.loads(old["body"])
    after = review(db, engine, tenant, request, request["target"])
    if action == "flagReview":
        return after
    if action == "flagCompare":
        before = review(db, engine, tenant, request, generation(b.get("source")))
        changed = [a["id"] for a, z in zip(before["results"], after["results"]) if not equal(a, z)]
        return {"before": before, "after": after, "changed": changed}
    receipt = {"request": ticket, "review": after}
    db.execute(
        "INSERT INTO flag_receipts VALUES(?,?,?,?)", (tenant, ticket, signature, json.dumps(receipt))
    )
    return receipt
