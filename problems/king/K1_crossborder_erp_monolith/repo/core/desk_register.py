"""Read and post the old counter's sequential cargo declarations."""
import json

from .errors import DomainError


def rejected():
    raise DomainError("invalid_recall", 422)


def fields(data, required, optional=()):
    if not isinstance(data, dict) or not set(required).issubset(data):
        rejected()


def label(value):
    if not isinstance(value, str) or not value or "\0" in value:
        rejected()
    try:
        value.encode("utf8")
    except UnicodeEncodeError:
        rejected()
    return value


def sequence(value, low=0, high=9007199254740991):
    if type(value) is not int or not low <= value <= high:
        rejected()
    return value


def pack(record):
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"))


def details(b):
    fields(b, ("book", "through", "statement", "lines", "covers"))
    if not isinstance(b["lines"], list) or not b["lines"] or not isinstance(b["covers"], list):
        rejected()
    cargo = {}
    for row in b["lines"]:
        fields(row, ("line", "lot", "ticket", "offset", "units"))
        if not isinstance(row["lot"], list) or len(row["lot"]) != 2:
            rejected()
        warehouse, batch = map(label, row["lot"])
        label(row["ticket"])
        sequence(row["units"], 1, 12)
        sequence(row["offset"])
        cargo[warehouse + "|" + batch] = {**row, "line": label(row["line"])}
    policies = {}
    for policy in b["covers"]:
        fields(policy, ("voucher", "lines"))
        if not isinstance(policy["lines"], list) or not policy["lines"]:
            rejected()
        voucher = label(policy["voucher"])
        policies[voucher] = {"voucher": voucher, "lines": sorted(label(x) for x in policy["lines"])}
    return {"book": label(b["book"]), "through": sequence(b["through"], 1, 1000000),
            "statement": label(b["statement"]), "lines": list(cargo.values()),
            "covers": [policies[v] for v in sorted(policies)]}


def fetch(db, tenant, claim, version=None):
    upper = 9007199254740991 if version is None else version
    row = db.execute("SELECT version,body FROM recall_form WHERE tenant=? AND claim=? AND version<=? "
                     "ORDER BY version DESC LIMIT 1", (tenant, claim, upper)).fetchone()
    if row is None:
        raise DomainError("recall_missing", 404)
    return {"version": row["version"], **details(json.loads(row["body"]))}


def file(db, body):
    fields(body, ("tenant", "claim", "notice", "base"))
    tenant, claim, notice = (label(body[k]) for k in ("tenant", "claim", "notice"))
    next_version = sequence(body["base"]) + 1
    document = pack(details(body))
    duplicate = db.execute("SELECT version,body FROM recall_form WHERE tenant=? AND claim=? AND notice=?",
                           (tenant, claim, notice)).fetchone()
    if duplicate:
        if duplicate["body"] != document:
            raise DomainError("recall_conflict")
        if duplicate["version"] != next_version:
            raise DomainError("recall_stale")
    else:
        count, = db.execute("SELECT COUNT(*) FROM recall_form WHERE tenant=? AND claim=?", (tenant, claim)).fetchone()
        if next_version != count + 1:
            raise DomainError("recall_stale")
        db.execute("INSERT INTO recall_form(tenant,claim,version,notice,body) VALUES(?,?,?,?,?)",
                   (tenant, claim, next_version, notice, document))
    return {"claim": claim, "version": next_version, "notice": notice}
