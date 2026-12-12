from timebook import period_of, timestamp
from packs import cover
from cycle_state import advance, freeze


def ingest(db, data, account):
    tenant, ident = data["tenant"], data["id"]
    instant, qty = timestamp(data["at"]), int(data["qty"])
    if not (0 < qty <= 100000000):
        raise ValueError("units")
    pack = data.get("pack")
    old = db.execute("SELECT * FROM usage WHERE tenant=? AND id=?", (tenant, ident)).fetchone()
    if old:
        equal = (old["instant"], old["quantity"], old["pack"]) == (instant, qty, pack)
        return (200, {"replayed": True, "id": ident}) if equal else (409, {"error": "receipt_conflict"})
    period = period_of(data["at"])
    if db.execute("SELECT 1 FROM invoice WHERE tenant=? AND period=? AND voided=0", (tenant, period)).fetchone():
        return 409, {"error": "closed"}
    freeze(db, tenant, period, account["plan"])
    covered = cover(db, tenant, pack, instant, qty)
    db.execute("INSERT INTO usage VALUES(?,?,?,?,?,?,?)", (tenant, ident, period, qty, instant, covered, pack))
    advance(db, tenant, period)
    return 201, {"id": ident, "period": period, "covered": covered, "replayed": False}
