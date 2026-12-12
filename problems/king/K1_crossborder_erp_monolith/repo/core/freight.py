import json
import re
from decimal import Decimal

from .errors import DomainError
from . import freight_grid


def text(value):
    if not isinstance(value, str) or not value.strip() or len(value.encode("utf-8")) > 96:
        raise DomainError("freight_packet", 422)
    return value


def parse(body):
    basis = body.get("basis")
    charges = body.get("charges")
    if basis not in ("shipped", "retained", "returned") or not isinstance(charges, list) or not 1 <= len(charges) <= 24:
        raise DomainError("freight_packet", 422)
    entries = []
    codes = set()
    for row in charges:
        if not isinstance(row, dict) or set(row) != {"code", "minor", "rate"}:
            raise DomainError("freight_packet", 422)
        code = text(row["code"])
        minor, rate = row["minor"], row["rate"]
        if (
            code in codes
            or not isinstance(minor, str)
            or not re.fullmatch(r"-?(0|[1-9][0-9]{0,29})", minor)
            or not isinstance(rate, str)
            or not re.fullmatch(r"(0|[1-9][0-9]{0,11})(\.[0-9]{1,12})?", rate)
            or not Decimal(rate)
        ):
            raise DomainError("freight_packet", 422)
        codes.add(code)
        entries.append((code, str(int(minor)), rate.rstrip("0").rstrip(".") if "." in rate else rate))
    source = (text(body.get("order")), basis, sorted(entries))
    return (*source, freight_grid.normalized(body["matrix"], entries)) if "matrix" in body else source


def remaining(db, tenant, order, basis):
    record = db.execute("SELECT returned FROM sales WHERE tenant=? AND doc=?", (tenant, order)).fetchone()
    if record is None:
        raise DomainError("unknown_order", 404)
    if basis == "returned":
        return returned_custody(db, tenant, order)
    rows = list(
        db.execute(
            "SELECT warehouse,units FROM dispatches WHERE tenant=? AND doc=? ORDER BY seq", (tenant, order)
        )
    )
    returned = record["returned"] if basis == "retained" else 0
    active = []
    for warehouse, units in reversed(rows):
        consumed = min(returned, units)
        returned -= consumed
        if units > consumed:
            active.append((warehouse, units - consumed))
    if not active:
        raise DomainError("freight_empty", 409)
    return list(reversed(active))


def quote(db, engine, tenant, revision, source):
    order, basis, charges = source[:3]
    rows = remaining(db, tenant, order, basis)
    components = [
        {"code": code, "minor": engine.call("freight-convert", amount, rate)[0]}
        for code, amount, rate in charges
    ]
    total = sum(int(row["minor"]) for row in components)
    additions = {}
    if len(source) == 4:
        grid = source[3]
        additions["matrix"] = freight_grid.shares_for(grid, charges, rows)
        portions = [str(grid["columns"][w]) for w, _ in rows]
    else:
        portions = engine.call("freight-split", total, *(units for _, units in rows))
    return {
        **additions,
        "order": order,
        "basis": basis,
        "revision": revision,
        "total": str(total),
        "charges": components,
        "lines": [
            {"warehouse": key, "units": units, "minor": minor}
            for (key, units), minor in zip(rows, portions, strict=True)
        ],
    }


def expected_revision(body, actual):
    revision = body.get("revision")
    if type(revision) is not int or revision < 0:
        raise DomainError("freight_packet", 422)
    if revision != actual:
        raise DomainError("freight_stale", 409)


def handle(db, engine, action, body, revision):
    tenant = body["tenant"]
    if action == "freight-quote":
        return quote(db, engine, tenant, revision, parse(body))
    if action == "freight-ledger":
        totals = {}
        notes = db.execute(
            "SELECT receipt FROM freight_notes WHERE tenant=? AND withdrawn=0 ORDER BY ticket", (tenant,)
        )
        for (receipt,) in notes:
            for row in json.loads(receipt)["lines"]:
                key = row["warehouse"]
                totals[key] = totals.get(key, 0) + int(row["minor"])
        return {
            "total": str(sum(totals.values())),
            "warehouses": {key: str(n) for key, n in sorted(totals.items())},
        }
    ticket = text(body.get("ticket"))
    old = db.execute("SELECT * FROM freight_notes WHERE tenant=? AND ticket=?", (tenant, ticket)).fetchone()
    if action == "freight-file":
        source = parse(body)
        signature = json.dumps(source, ensure_ascii=False, separators=(",", ":"))
        if old:
            if old["signature"] != signature:
                raise DomainError("freight_conflict", 409)
            return json.loads(old["receipt"])
        expected_revision(body, revision)
        receipt = dict(quote(db, engine, tenant, revision, source), ticket=ticket)
        db.execute(
            "INSERT INTO freight_notes(tenant,ticket,signature,receipt) VALUES(?,?,?,?)",
            (tenant, ticket, signature, json.dumps(receipt)),
        )
        return receipt
    if old is None:
        raise DomainError("freight_note", 404)
    receipt = json.loads(old["receipt"])
    if action == "freight-withdraw" and not old["withdrawn"]:
        expected_revision(body, revision)
        db.execute("UPDATE freight_notes SET withdrawn=1 WHERE tenant=? AND ticket=?", (tenant, ticket))
    return dict(receipt, withdrawn=bool(old["withdrawn"]) or action == "freight-withdraw")

def returned_custody(db, tenant, order):
    quantities = {}
    rows = db.execute(
        "SELECT r.ref,r.units,s.destination,x.recovery FROM returns r "
        "LEFT JOIN settlements s ON s.tenant=r.tenant AND s.ref=r.ref "
        "LEFT JOIN dock_closeout_slip b ON b.tenant=r.tenant AND b.ref=r.ref "
        "LEFT JOIN closeout_recovery x ON x.tenant=b.tenant AND x.closeout=b.closeout "
        "WHERE r.tenant=? AND r.doc=? ORDER BY r.rowid", (tenant, order))
    for ref, count, destination, recovery in rows:
        if destination is not None and recovery is None:
            held = [(destination, count)]
        else:
            held = db.execute("SELECT warehouse,units FROM moves WHERE tenant=? AND ref=? AND reason='return' "
                              "ORDER BY id", (tenant, ref))
        for warehouse, units in held:
            quantities[warehouse] = quantities.get(warehouse, 0) + units
    if not quantities:
        raise DomainError("freight_empty")
    return list(quantities.items())
