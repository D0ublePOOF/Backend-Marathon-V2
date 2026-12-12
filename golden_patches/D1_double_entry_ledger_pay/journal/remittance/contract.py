import re
from errors import Rejected

DECIMAL = re.compile(r"[0-9]{1,30}\Z")


def code(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 96:
        raise Rejected("INVALID")
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        raise Rejected("INVALID")
    return value


def cents(value, positive=False):
    if not isinstance(value, str) or DECIMAL.fullmatch(value) is None:
        raise Rejected("INVALID")
    digits = str(int(value))
    if positive and digits == "0":
        raise Rejected("INVALID")
    return digits


def bounded(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise Rejected("INVALID")
    return value


def records(value):
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise Rejected("INVALID")
    return value


def unique(items, field):
    keys = [row[field] for row in items]
    if len(keys) != len(set(keys)):
        raise Rejected("INVALID")


def mandate(req):
    bills = []
    for row in records(req.get("bills")):
        bills.append({
            "id": code(row.get("id")),
            "pool": code(row.get("pool")),
            "rank": bounded(row.get("rank"), 0, 99),
            "weight": bounded(row.get("weight"), 1, 100),
            "face": cents(row.get("face"), positive=True),
        })
    unique(bills, "id")
    return {"plan": code(req.get("plan")), "merchant": code(req.get("merchant")),
            "bills": sorted(bills, key=lambda row: row["id"])}


def archive(req):
    revision = cents(req.get("revision"))
    events = []
    for row in records(req.get("events")):
        kind = row.get("kind")
        origin = row.get("origin")
        if kind not in ("P", "R") or (kind == "P" and origin is not None):
            raise Rejected("INVALID")
        rev = cents(row.get("rev"), positive=True)
        if int(rev) > int(revision):
            raise Rejected("INVALID")
        events.append({
            "rev": rev, "ref": code(row.get("ref")), "kind": kind,
            "from": code(row.get("from")), "to": code(row.get("to")),
            "principal": cents(row.get("principal"), positive=True),
            "origin": None if kind == "P" else code(origin),
        })
    unique(events, "ref")
    unique(events, "rev")
    return {"tape": code(req.get("tape")), "merchant": code(req.get("merchant")),
            "revision": revision, "events": sorted(events, key=lambda row: int(row["rev"]))}


def application(req):
    source = req.get("source")
    if not isinstance(source, dict) or set(source) not in ({"batch"}, {"tape"}):
        raise Rejected("INVALID")
    key = next(iter(source))
    routes = [{"payer": code(row.get("payer")), "pool": code(row.get("pool"))}
              for row in records(req.get("routes"))]
    unique(routes, "payer")
    parent = req.get("parent")
    return {
        "roll": code(req.get("roll")), "plan": code(req.get("plan")),
        "parent": None if parent is None else code(parent),
        "source": {key: code(source[key])},
        "routes": sorted(routes, key=lambda row: row["payer"]),
    }
