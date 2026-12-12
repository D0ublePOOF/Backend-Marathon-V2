from .errors import DomainError
from . import settlement_history
from .values import amount, whole


def receipt(db, tenant, ref, destination, rate):
    existing = db.execute("SELECT destination,rate,variance,revision FROM settlements WHERE tenant=? AND ref=?",
                          (tenant, ref)).fetchone()
    if existing is None:
        return None
    if existing["destination"] != destination or existing["rate"] != rate:
        raise DomainError("document_conflict")
    return {"return_ref": ref, **dict(existing)}


def move(db, tenant, ref, destination, request_units):
    sources = db.execute(
        "SELECT warehouse,units FROM moves WHERE tenant=? AND ref=? AND reason='return' ORDER BY id",
        (tenant, ref),
    ).fetchall()
    if sum(row["units"] for row in sources) != request_units:
        raise DomainError("incomplete_return")
    for source in sources:
        warehouse, units = source["warehouse"], source["units"]
        if warehouse == destination:
            continue
        changed = db.execute(
            "UPDATE bins SET on_hand=on_hand-? WHERE tenant=? AND warehouse=? AND on_hand>=?",
            (units, tenant, warehouse, units),
        )
        if changed.rowcount != 1:
            raise DomainError("dock_stock_changed")
        db.execute("UPDATE bins SET on_hand=on_hand+? WHERE tenant=? AND warehouse=?",
                   (units, tenant, destination))
        db.executemany("INSERT INTO moves(tenant,warehouse,ref,units,reason) VALUES(?,?,?,?,?)",
                       [(tenant, warehouse, ref, -units, "dock-out"), (tenant, destination, ref, units, "dock-in")])


def settle(db, engine, body, revision):
    if "amendment" in body:
        return amend(db, engine, body, revision)
    tenant, ref, destination = (body[key] for key in ("tenant", "return_ref", "destination"))
    rate = amount(body["rate"], fractional=True)
    recorded = receipt(db, tenant, ref, destination, rate)
    if recorded is not None:
        return recorded
    if whole(body["revision"], 0) != revision:
        raise DomainError("stale_book")
    returned = db.execute("SELECT units,amount FROM returns WHERE tenant=? AND ref=?", (tenant, ref)).fetchone()
    if not returned:
        raise DomainError("unknown_return", 404)
    if not db.execute("SELECT 1 FROM bins WHERE tenant=? AND warehouse=?", (tenant, destination)).fetchone():
        raise DomainError("unknown_dock", 404)
    variance, = engine.call("dock", returned["amount"], rate)
    move(db, tenant, ref, destination, returned["units"])
    db.execute("INSERT INTO settlements VALUES(?,?,?,?,?,?)", (tenant, ref, destination, rate, variance, revision+1))
    return {"return_ref": ref,"destination": destination,"rate": rate,"variance": variance,"revision": revision+1}

def amend(db, engine, body, revision):
    import json
    import re
    fields = body["amendment"]
    if not isinstance(fields, dict) or not {"memo", "after"} <= fields.keys():
        raise DomainError("invalid_amendment", 422)
    option = set(fields) - {"memo", "after"}
    if option == {"effective_day"}:
        field = "effective_day"
        additional = settlement_history.day(fields[field], "invalid_amendment")
    elif option == {"voids"}:
        field, additional = "voids", fields["voids"]
        if not isinstance(additional, str) or not additional.strip() or len(additional.encode("utf8")) > 96:
            raise DomainError("invalid_amendment", 422)
    elif not option:
        field, additional = None, None
    else:
        raise DomainError("invalid_amendment", 422)
    memo, after = fields["memo"], fields["after"]
    incoming, rate_text = body["revision"], body["rate"]
    if (not isinstance(memo, str) or not memo.strip() or len(memo.encode("utf-8")) > 96
            or type(after) is not int or after < 1 or type(incoming) is not int or incoming < 0
            or not isinstance(rate_text, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,11})(\.[0-9]{1,8})?", rate_text)):
        raise DomainError("invalid_amendment", 422)
    rate = rate_text.rstrip("0").rstrip(".") if "." in rate_text else rate_text
    if rate == "0":
        raise DomainError("invalid_amendment", 422)
    merchant, ref, destination = body["tenant"], body["return_ref"], body["destination"]
    signature = [ref, destination, rate, after] + ([field, additional] if field else [])
    key = json.dumps(signature, ensure_ascii=False)
    saved = db.execute("SELECT signature,response FROM settlement_amendment WHERE tenant=? AND memo=?",
                       (merchant, memo)).fetchone()
    if saved is not None:
        if key != saved["signature"]:
            raise DomainError("amendment_conflict")
        return json.loads(saved["response"])
    original = db.execute("SELECT s.destination,s.revision,s.variance,r.amount FROM settlements s "
                          "JOIN returns r ON r.tenant=s.tenant AND r.ref=s.ref WHERE s.tenant=? AND s.ref=?",
                          (merchant, ref)).fetchone()
    if original is None:
        raise DomainError("unknown_settlement", 404)
    if original["destination"] != destination:
        raise DomainError("amend_destination")
    latest = db.execute("SELECT response FROM settlement_amendment WHERE tenant=? AND ref=? "
                        "ORDER BY revision DESC LIMIT 1", (merchant, ref)).fetchone()
    head = json.loads(latest["response"]) if latest else original
    if head["revision"] != after:
        raise DomainError("amend_predecessor")
    if incoming != revision:
        raise DomainError("stale_book")
    if field == "voids":
        variance = settlement_history.void_balance(db, merchant, ref, additional, rate, original["variance"], revision)
    else:
        variance, = engine.call("dock", original["amount"], rate)
    receipt = {"memo": memo, "return_ref": ref, "destination": destination, "rate": rate,
               "previous": after, "base_revision": revision, "revision": revision + 1,
               "delta": str(int(variance) - int(head["variance"])), "variance": variance}
    if field:
        receipt[field] = additional
    db.execute("INSERT INTO settlement_amendment VALUES(?,?,?,?,?,?)",
               (merchant, memo, ref, key, json.dumps(receipt, ensure_ascii=False), revision + 1))
    return receipt
