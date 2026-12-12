"""Effective business periods viewed at a fixed journal revision."""

import json
import re
from datetime import date, timedelta
from .errors import DomainError


def day(value, error="invalid_period"):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            date.fromisoformat(value)
            return value
        except ValueError:
            pass
    raise DomainError(error, 422)


def window(value):
    if not isinstance(value, dict) or set(value) != {"from", "through"}:
        raise DomainError("invalid_period", 422)
    start, end = day(value["from"]), day(value["through"])
    if start > end:
        raise DomainError("invalid_period", 422)
    return {"from": start, "through": end}


def amendments(db, tenant, ref, known):
    return [
        json.loads(r[0])
        for r in db.execute(
            "SELECT response FROM settlement_amendment WHERE tenant=? AND ref=? AND revision<=? ORDER BY revision",
            (tenant, ref, known),
        )
    ]


def active(rows):
    crossed = {r["voids"] for r in rows if "voids" in r}
    return [r for r in rows if "voids" not in r and r["memo"] not in crossed]


def void_balance(db, tenant, ref, target, rate, original, revision):
    rows = active(amendments(db, tenant, ref, revision))
    if not any(r.get("effective_day") and r["memo"] == target and r["rate"] == rate for r in rows):
        raise DomainError("amend_target")
    remaining = [r for r in rows if r["memo"] != target]
    return remaining[-1]["variance"] if remaining else original


def periods(original, changes, span):
    first, end = span["from"], span["through"]
    events = {"": {**dict(original), "memo": None}}
    # Rows arrive in recorded order: the latest visible instruction wins one effective day.
    for row in active(changes):
        events[row.get("effective_day", "")] = row
    cutoffs = sorted(d for d in events if first < d <= end)
    sources = [events[max(d for d in events if d <= first)], *(events[d] for d in cutoffs)]
    starts = [first, *cutoffs]
    output = []
    for idx, (start, src) in enumerate(zip(starts, sources)):
        thru = (
            end
            if idx + 1 == len(starts)
            else (date.fromisoformat(starts[idx + 1]) - timedelta(days=1)).isoformat()
        )
        output.append(
            {
                "from": start,
                "through": thru,
                "memo": src["memo"],
                "rate": src["rate"],
                "variance": src["variance"],
                "recorded": src["revision"],
            }
        )
    return output


def period_report(db, tenant, span, known):
    reports = []
    for original in db.execute(
        "SELECT ref,destination,revision,rate,variance FROM settlements "
        "WHERE tenant=? AND revision<=? ORDER BY ref",
        (tenant, known),
    ):
        changes = amendments(db, tenant, original["ref"], known)
        reports.append(
            {
                "ref": original["ref"],
                "destination": original["destination"],
                "periods": periods(original, changes, span),
            }
        )
    return {**span, "known": known, "rows": reports}


def attachment(db, tenant, packet):
    return db.execute(
        "SELECT first_day,last_day,known,report FROM clearance_periods WHERE tenant=? AND packet=?",
        (tenant, packet),
    ).fetchone()


def before_draft(db, body):
    tenant, packet = body["tenant"], body["packet"]
    span = window(body["window"]) if "window" in body else None
    existed = db.execute(
        "SELECT 1 FROM clearance_packets WHERE tenant=? AND packet=?", (tenant, packet)
    ).fetchone()
    if existed:
        filing = attachment(db, tenant, packet)
        old = {"from": filing[0], "through": filing[1]} if filing else None
        if old != span:
            raise DomainError("packet_conflict")
    return span if not existed else None


def file_period(db, tenant, packet, span, known):
    content = json.dumps(period_report(db, tenant, span, known), ensure_ascii=False)
    db.execute(
        "INSERT INTO clearance_periods VALUES(?,?,?,?,?,?)",
        (tenant, packet, span["from"], span["through"], known, content),
    )


def report(db, body, revision):
    tenant = body["tenant"]
    if "packet" in body:
        if any(k in body for k in ["from", "through", "known"]):
            raise DomainError("invalid_period", 422)
        packet = body["packet"]
        if not isinstance(packet, str):
            raise DomainError("invalid_period", 422)
        saved = attachment(db, tenant, packet)
        if saved is None:
            present = db.execute(
                "SELECT 1 FROM clearance_packets WHERE tenant=? AND packet=?", (tenant, packet)
            ).fetchone()
            raise DomainError("packet_conflict" if present else "unknown_packet", 409 if present else 404)
        return json.loads(saved["report"])
    span = window({"from": body.get("from"), "through": body.get("through")})
    known = body.get("known", revision)
    if type(known) is not int or known < 0:
        raise DomainError("invalid_period", 422)
    if known > revision:
        raise DomainError("stale_book")
    return period_report(db, tenant, span, known)
