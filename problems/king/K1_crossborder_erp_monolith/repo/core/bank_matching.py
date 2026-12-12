"""Archive-backed bank statements and their immutable review generations."""
import json
import re

from .bank_allocations import allocate
from .errors import DomainError

WRITE_ACTIONS = {"bank-open", "bank-claim", "bank-release", "bank-refresh", "bank-close"}


def pack(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def invalid():
    raise DomainError("invalid_bank", 422)


def text(value):
    if not isinstance(value, str) or not value.strip():
        invalid()
    try:
        length = len(value.encode("utf-8"))
    except UnicodeEncodeError:
        invalid()
    if length > 96:
        invalid()
    return value


def sequence(value):
    if type(value) is not int or not 0 <= value <= 9007199254740991:
        invalid()
    return value


def references(value, *, empty=False):
    if not isinstance(value, list) or not (0 if empty else 1) <= len(value) <= 12:
        invalid()
    result = sorted(text(item) for item in value)
    if len(set(result)) != len(result):
        invalid()
    return result


def check_groups(lines):
    pending = {row["line"]: set(row["refs"]) for row in lines}
    while pending:
        _, refs = pending.popitem()
        count = 1
        while True:
            neighbors = [line for line, other in pending.items() if refs & other]
            if not neighbors:
                break
            for line in neighbors:
                refs.update(pending.pop(line))
            count += len(neighbors)
        if count > 8 or len(refs) > 12:
            invalid()


def opening(body):
    packet, flow, currency = text(body.get("packet")), body.get("flow"), body.get("currency")
    if flow not in ("in", "out") or not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
        invalid()
    items = body.get("lines")
    if not isinstance(items, list) or not 1 <= len(items) <= 96:
        invalid()
    lines = []
    for item in items:
        if not isinstance(item, dict) or set(item) != {"line", "minor", "refs"}:
            invalid()
        line, minor = text(item["line"]), item["minor"]
        if not isinstance(minor, str) or not re.fullmatch("[1-9][0-9]{0,59}", minor):
            invalid()
        lines.append({"line": line, "minor": minor, "refs": references(item["refs"], empty=True)})
    if len({row["line"] for row in lines}) != len(lines):
        invalid()
    check_groups(lines)
    return {"packet": packet, "flow": flow, "currency": currency,
            "lines": sorted(lines, key=lambda row: row["line"])}


def source_faces(db, tenant, spec):
    packet, flow, currency = spec["packet"], spec["flow"], spec["currency"]
    head = db.execute("SELECT state,book_revision FROM clearance_packets WHERE tenant=? AND packet=?",
                      (tenant, packet)).fetchone()
    if head is None:
        raise DomainError("unknown_packet", 404)
    if head["state"] != "sealed":
        raise DomainError("unsealed_packet")
    if not db.execute("SELECT 1 FROM clearance_evidence_book WHERE tenant=? AND packet=?",
                      (tenant, packet)).fetchone():
        raise DomainError("bank_evidence")
    wanted = {ref for line in spec["lines"] for ref in line["refs"]}
    rows = db.execute("SELECT bucket,contents FROM clearance_evidence WHERE tenant=? AND packet=? "
                      "AND bucket IN ('sale','return') ORDER BY ordinal", (tenant, packet))
    sales, returns = {}, []
    for bucket, content in rows:
        row = json.loads(content)
        if bucket == "sale":
            sales[row["doc"]] = int(row["total"])
        else:
            returns.append(row)
    faces = {}
    if flow == "in" and currency == "CNY":
        for credit in returns:
            sales[credit["doc"]] -= int(credit["amount"])
        faces = {ref: value for ref, value in sales.items() if ref in wanted and value > 0}
    elif flow == "out":
        for credit in returns:
            ref = credit["ref"]
            if ref not in wanted:
                continue
            original = db.execute("SELECT response FROM receipts WHERE tenant=? AND kind='refund' AND ref=?",
                                  (tenant, ref)).fetchone()
            if original is None:
                raise DomainError("bank_evidence")
            payout = json.loads(original[0]).get("payout")
            unit, value = ("CNY", credit["amount"]) if payout is None else (payout["currency"], payout["minor"])
            if unit == currency and int(value) > 0:
                faces[ref] = int(value)
    return head["book_revision"], faces


def spent(db, scope, faces):
    tenant, flow, currency = scope
    rows = db.execute("SELECT ref FROM bank_applied WHERE tenant=? AND flow=? AND currency=?",
                      (tenant, flow, currency))
    return {r[0] for r in rows if r[0] in faces}


def version(db, key, generation=None):
    if generation is None:
        row = db.execute("SELECT report FROM bank_version WHERE tenant=? AND statement=? "
                         "ORDER BY generation DESC LIMIT 1", key).fetchone()
    else:
        row = db.execute("SELECT report FROM bank_version WHERE tenant=? AND statement=? AND generation=?",
                         (*key, generation)).fetchone()
    if row is None:
        raise DomainError("unknown_bank_generation", 404)
    return json.loads(row[0])


def save(db, key, decision, signature, report):
    db.execute("INSERT INTO bank_version(tenant,statement,generation,decision,signature,report) "
               "VALUES(?,?,?,?,?,?)", (*key, report["generation"], decision, signature, pack(report)))
    return report


def file_statement(db, key, known, body):
    spec = opening(body)
    signature = pack(spec)
    if known is not None:
        if known["spec"] != signature:
            raise DomainError("bank_conflict")
        return version(db, key, 0)
    tenant, statement = key
    revision, faces = source_faces(db, tenant, spec)
    unavailable = spent(db, (tenant, spec["flow"], spec["currency"]), faces)
    locks = {row["line"]: set() for row in spec["lines"]}
    objective, rows = allocate(spec["lines"], faces, locks, unavailable)
    db.execute("INSERT INTO bank_statement(tenant,statement,packet,book_revision,spec,faces) VALUES(?,?,?,?,?,?)",
               (*key, spec["packet"], revision, signature, pack({r: str(v) for r, v in faces.items()})))
    report = {"statement": statement, "packet": spec["packet"], "book_revision": revision,
              "flow": spec["flow"], "currency": spec["currency"], "generation": 0, "closed": False,
              "objective": objective, "rows": rows, "changed": sorted(locks), "unavailable": sorted(unavailable)}
    return save(db, key, None, signature, report)


def change_claims(action, spec, body, faces, locks, unavailable):
    line, refs = body["line"], set(body["refs"])
    entries = {row["line"]: row for row in spec["lines"]}
    if line not in entries:
        raise DomainError("unknown_bank_line", 404)
    if action == "bank-release":
        if not refs <= locks[line]:
            raise DomainError("bank_not_claimed")
        locks[line].difference_update(refs)
        return
    entry = entries[line]
    if not refs <= (set(entry["refs"]) & (faces.keys() - unavailable)):
        raise DomainError("bank_ineligible")
    if refs & set().union(*locks.values()):
        raise DomainError("bank_claimed")
    if sum(faces[ref] for ref in locks[line] | refs) > int(entry["minor"]):
        raise DomainError("bank_over_line")
    locks[line].update(refs)


def settlement(db, scope, statement, rows, faces):
    paid = suspense = 0
    lines = []
    for row in rows:
        refs = row["required"] if row["status"] in ("confirmed", "manual") else row["locked"]
        applied = sum(faces[r] for r in refs)
        difference = int(row["minor"]) - applied
        db.executemany("INSERT INTO bank_applied(tenant,flow,currency,ref,statement,line,minor) "
                       "VALUES(?,?,?,?,?,?,?)",
                       [(*scope, ref, statement, row["line"], str(faces[ref])) for ref in refs])
        lines.append({"line": row["line"], "applied": refs, "applied_minor": str(applied),
                      "suspense_minor": str(difference)})
        paid += applied
        suspense += difference
    return {"applied_minor": str(paid), "suspense_minor": str(suspense), "lines": lines}


def handle(db, action, body):
    key = body["tenant"], text(body.get("statement"))
    known = db.execute("SELECT spec,faces FROM bank_statement WHERE tenant=? AND statement=?", key).fetchone()
    if action == "bank-open":
        return file_statement(db, key, known, body)
    if action == "bank-review":
        generation = sequence(body["generation"]) if "generation" in body else None
        if known is None:
            raise DomainError("unknown_bank_statement", 404)
        return version(db, key, generation)

    base, decision = sequence(body.get("base")), text(body.get("decision"))
    edit = {}
    if action in ("bank-claim", "bank-release"):
        edit = {"line": text(body.get("line")), "refs": references(body.get("refs"))}
    signature = pack([action, edit])
    if known is None:
        raise DomainError("unknown_bank_statement", 404)
    old = db.execute("SELECT signature,report FROM bank_version "
                     "WHERE tenant=? AND statement=? AND decision=?", (*key, decision)).fetchone()
    if old is not None:
        if old["signature"] != signature:
            raise DomainError("bank_conflict")
        return json.loads(old["report"])

    prior = version(db, key)
    if prior["closed"]:
        raise DomainError("bank_closed")
    if base != prior["generation"]:
        raise DomainError("stale_bank")
    spec = json.loads(known["spec"])
    faces = {ref: int(value) for ref, value in json.loads(known["faces"]).items()}
    scope = key[0], spec["flow"], spec["currency"]
    locks = {row["line"]: set(row["locked"]) for row in prior["rows"]}
    unavailable = set(prior["unavailable"])
    if action in ("bank-claim", "bank-release"):
        change_claims(action, spec, edit, faces, locks, unavailable)
    elif action == "bank-refresh":
        unavailable = spent(db, scope, faces)
        for held in locks.values():
            held.difference_update(unavailable)
    elif action == "bank-close" and spent(db, scope, faces) != unavailable:
        raise DomainError("bank_refresh_required")

    objective, rows = allocate(spec["lines"], faces, locks, unavailable)
    previous = {row["line"]: row for row in prior["rows"]}
    changed = [row["line"] for row in rows if row != previous[row["line"]]]
    report = {**prior, "generation": base + 1, "closed": action == "bank-close", "changed": changed,
              "unavailable": sorted(unavailable), "objective": objective, "rows": rows}
    if report["closed"]:
        report["settlement"] = settlement(db, scope, key[1], rows, faces)
    return save(db, key, decision, signature, report)
