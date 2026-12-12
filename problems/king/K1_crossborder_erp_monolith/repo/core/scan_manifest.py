"""Match signed scanner intervals with kiosk receipts and physical warehouse returns."""

import json
from .errors import DomainError


def invalid():
    raise DomainError("invalid_scan", 422)


def name(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value.encode("utf8")) > limit:
        invalid()
    return value


def sequence(v):
    if not isinstance(v, str) or not 1 <= len(v) <= 40 or not v.isascii() or not v.isdecimal():
        invalid()
    return int(v)


def extent(body):
    first, last = sequence(body.get("first")), sequence(body.get("last"))
    if first > last:
        invalid()
    return first, last


def canonical(body):
    device, sheet = name(body.get("device"), 64), name(body.get("sheet"), 96)
    first, last = extent(body)
    marks = body.get("marks")
    if not isinstance(marks, list) or len(marks) > 256:
        invalid()
    items = {}
    for row in marks:
        if not isinstance(row, dict) or set(row) != {"sequence", "order", "units", "landed"}:
            invalid()
        seq = sequence(row["sequence"])
        units, landed = row["units"], row["landed"]
        if (
            not first <= seq <= last
            or seq in items
            or type(units) is not int
            or not 1 <= units <= 1000000
            or not isinstance(landed, dict)
            or not landed
        ):
            invalid()
        if (
            any(type(n) is not int or not 1 <= n <= units for n in landed.values())
            or sum(landed.values()) != units
        ):
            invalid()
        items[seq] = {
            "sequence": str(seq),
            "order": name(row["order"], 96),
            "units": units,
            "landed": {name(w, 96): n for w, n in sorted(landed.items())},
        }
    return {
        "device": device,
        "sheet": sheet,
        "first": str(first),
        "last": str(last),
        "marks": [items[n] for n in sorted(items)],
    }


def sheets(db, tenant, device):
    return [
        json.loads(r[0])
        for r in db.execute("SELECT body FROM scan_sheets WHERE tenant=? AND device=?", (tenant, device))
    ]


def publish(db, body):
    tenant = body["tenant"]
    incoming = canonical(body)
    device, sheet = incoming["device"], incoming["sheet"]
    first, last = int(incoming["first"]), int(incoming["last"])
    existing = sheets(db, tenant, device)
    for old in existing:
        if old["sheet"] == sheet:
            if old != incoming:
                raise DomainError("scan_manifest_conflict")
            return old

    def section(row, begin, end):
        return {int(mark["sequence"]): mark for mark in row["marks"] if begin <= int(mark["sequence"]) <= end}

    for old in existing:
        begin, end = max(first, int(old["first"])), min(last, int(old["last"]))
        if begin <= end:
            prior, current = section(old, begin, end), section(incoming, begin, end)
            if prior != current:
                raise DomainError("scan_overlap")
    db.execute(
        "INSERT INTO scan_sheets VALUES(?,?,?,?)",
        (tenant, device, sheet, json.dumps(incoming, ensure_ascii=False)),
    )
    return incoming


def source_claims(db, tenant, device, first, last):
    intervals, marks = [], {}
    for sheet in sheets(db, tenant, device):
        start, end = max(first, int(sheet["first"])), min(last, int(sheet["last"]))
        if start <= end:
            intervals.append((start, end))
            for row in sheet["marks"]:
                seq = int(row["sequence"])
                if start <= seq <= end:
                    marks[seq] = row
    cursor = first
    gaps = []
    for a, b in sorted(intervals):
        if cursor < a:
            gaps.append((cursor, a - 1))
        cursor = max(cursor, b + 1)
    if cursor <= last:
        gaps.append((cursor, last))
    return marks, gaps


def booked_scans(db, tenant, device, first, last):
    records = {}
    for row in db.execute(
        "SELECT s.seq,s.ref,r.doc,r.units FROM offline_refund s "
        "LEFT JOIN returns r ON r.tenant=s.tenant AND r.ref=s.ref "
        "WHERE s.tenant=? AND s.device=?",
        (tenant, device),
    ):
        seq = int(row["seq"])
        if first <= seq <= last:
            records[seq] = row
    return records


def read(db, tenant, device, first, last):
    marks, gaps = source_claims(db, tenant, device, first, last)
    receipts = booked_scans(db, tenant, device, first, last)
    waiting, conflicts = [], []
    matched, unlisted = 0, 0
    for seq in sorted(marks.keys() | receipts.keys()):
        mark, receipt = marks.get(seq), receipts.get(seq)
        if mark is None and any(a <= seq <= b for a, b in gaps):
            continue
        reason = None
        if mark is None:
            unlisted += 1
            reason = "unlisted"
        elif receipt is None:
            waiting.append(seq)
        elif (mark["order"], mark["units"]) != (receipt["doc"], receipt["units"]):
            reason = "receipt"
        else:
            actual = dict(
                db.execute(
                    "SELECT warehouse,sum(units) FROM moves WHERE tenant=? AND ref=? "
                    "AND reason='return' GROUP BY warehouse",
                    (tenant, receipt["ref"]),
                )
            )
            if actual != mark["landed"]:
                reason = "warehouse"
            else:
                matched += 1
        if reason is not None:
            conflicts.append({"sequence": str(seq), "reason": reason})
    blocked = min([a for a, _ in gaps] + waiting + [int(r["sequence"]) for r in conflicts], default=last + 1)
    covered = last - first + 1 - sum(b - a + 1 for a, b in gaps)
    return {
        "device": device,
        "first": str(first),
        "last": str(last),
        "through": str(blocked - 1) if blocked > first else None,
        "gaps": [[str(a), str(b)] for a, b in gaps],
        "waiting": [str(n) for n in waiting],
        "conflicts": conflicts,
        "matched": matched,
        "cleared_skips": str(covered - len(marks) - unlisted),
    }


def report(db, body):
    tenant, device = body["tenant"], name(body.get("device"), 64)
    if "cut" in body:
        if "first" in body or "last" in body:
            invalid()
        cut = name(body["cut"], 96)
        row = db.execute(
            "SELECT body FROM scan_cuts WHERE tenant=? AND device=? AND cut=?", (tenant, device, cut)
        ).fetchone()
        if row is None:
            raise DomainError("unknown_scan_cut", 404)
        return json.loads(row[0])
    return read(db, tenant, device, *extent(body))


def seal(db, body):
    tenant, device, cut = body["tenant"], name(body.get("device"), 64), name(body.get("cut"), 96)
    first, last = extent(body)
    row = db.execute(
        "SELECT body FROM scan_cuts WHERE tenant=? AND device=? AND cut=?", (tenant, device, cut)
    ).fetchone()
    if row is not None:
        old = json.loads(row[0])
        if (old["first"], old["last"]) != (str(first), str(last)):
            raise DomainError("scan_manifest_conflict")
        return old
    result = read(db, tenant, device, first, last)
    if result["through"] != str(last):
        raise DomainError("scan_incomplete")
    receipt = dict(result, cut=cut)
    db.execute(
        "INSERT INTO scan_cuts VALUES(?,?,?,?)",
        (tenant, device, cut, json.dumps(receipt, ensure_ascii=False)),
    )
    return receipt
