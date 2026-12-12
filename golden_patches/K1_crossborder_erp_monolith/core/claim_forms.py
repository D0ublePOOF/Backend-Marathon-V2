"""Recall declarations and the revisions accepted by a merchant's counter."""

import json

from .errors import DomainError


MAX_SEQUENCE = 2**53 - 1
BUSINESS_FIELDS = ("book", "statement", "through", "lines", "covers")


def invalid():
    raise DomainError("invalid_recall", 422)


def label(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 80 or "\0" in value:
        invalid()
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        invalid()
    return value


def sequence(value, low=0, high=MAX_SEQUENCE):
    if type(value) is not int or not low <= value <= high:
        invalid()
    return value


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        invalid()


def pack(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def claim_lines(items):
    if not isinstance(items, list) or not 1 <= len(items) <= 6:
        invalid()
    lines = []
    for item in items:
        fields(item, ("line", "lot", "ticket", "offset", "units"))
        lot = item["lot"]
        if not isinstance(lot, list) or len(lot) != 2:
            invalid()
        lines.append({
            "line": label(item["line"]),
            "lot": [label(part) for part in lot],
            "ticket": label(item["ticket"]),
            "offset": sequence(item["offset"]),
            "units": sequence(item["units"], 1, 12),
        })

    if (len({row["line"] for row in lines}) != len(lines)
            or len({tuple(row["lot"]) for row in lines}) != len(lines)
            or sum(row["units"] for row in lines) > 12):
        invalid()
    sections = sorted((row["ticket"], row["offset"], row["offset"] + row["units"]) for row in lines)
    for before, after in zip(sections, sections[1:]):
        if before[0] == after[0] and before[2] > after[1]:
            invalid()
    return sorted(lines, key=lambda row: row["line"])


def cover_notes(items, names):
    if not isinstance(items, list) or len(items) > 12:
        invalid()
    covers = []
    vouchers = set()
    for item in items:
        fields(item, ("voucher", "lines"))
        voucher = label(item["voucher"])
        targets = item["lines"]
        if voucher in vouchers or not isinstance(targets, list) or not 1 <= len(targets) <= len(names):
            invalid()
        targets = [label(target) for target in targets]
        if len(set(targets)) != len(targets) or not set(targets) <= names:
            invalid()
        covers.append({"voucher": voucher, "lines": targets})
        vouchers.add(voucher)
    return covers


def business_details(body):
    lines = claim_lines(body["lines"])
    return {
        "book": label(body["book"]),
        "statement": label(body["statement"]),
        "through": sequence(body["through"], 1, 1_000_000),
        "lines": lines,
        "covers": cover_notes(body["covers"], {row["line"] for row in lines}),
    }


def fetch(db, tenant, claim, version=None):
    if version is None:
        row = db.execute("SELECT version,body FROM recall_form WHERE tenant=? AND claim=? "
                         "ORDER BY version DESC LIMIT 1", (tenant, claim)).fetchone()
    else:
        row = db.execute("SELECT version,body FROM recall_form WHERE tenant=? AND claim=? AND version=?",
                         (tenant, claim, version)).fetchone()
    if row is None:
        raise DomainError("recall_missing", 404)
    return {"version": row["version"], **business_details(json.loads(row["body"]))}


def file(db, body):
    fields(body, ("tenant", "claim", "notice", "base", *BUSINESS_FIELDS))
    tenant, claim, notice = (label(body[name]) for name in ("tenant", "claim", "notice"))
    base = sequence(body["base"])
    details = business_details(body)

    old = db.execute("SELECT version,body FROM recall_form WHERE tenant=? AND claim=? AND notice=?",
                     (tenant, claim, notice)).fetchone()
    if old is not None:
        if business_details(json.loads(old["body"])) != details:
            raise DomainError("recall_conflict")
        return {"claim": claim, "notice": notice, "version": old["version"]}

    head = db.execute("SELECT COALESCE(MAX(version),0) FROM recall_form WHERE tenant=? AND claim=?",
                      (tenant, claim)).fetchone()[0]
    if base != head:
        raise DomainError("recall_stale")
    version = head + 1
    db.execute("INSERT INTO recall_form(tenant,claim,version,notice,body) VALUES(?,?,?,?,?)",
               (tenant, claim, version, notice, pack(details)))
    return {"claim": claim, "notice": notice, "version": version}
