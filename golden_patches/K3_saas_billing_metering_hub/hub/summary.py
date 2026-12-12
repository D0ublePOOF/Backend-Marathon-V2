from pricing import price
from cycle_state import terms


def summary(db, tenant, period):
    row = db.execute("SELECT plan FROM cycle WHERE tenant=? AND period=?", (tenant, period)).fetchone()
    if row is None:
        return {"period": period, "units": 0, "covered": 0, "cents": 0, "plan": None}
    totals = db.execute("SELECT sum(quantity),sum(covered) FROM usage WHERE tenant=? AND period=?", (tenant, period)).fetchone()
    units, covered = totals[0] or 0, totals[1] or 0
    metered = db.execute("SELECT units FROM meter_rollup WHERE tenant=? AND period=?", (tenant, period)).fetchone()
    if metered:
        units += metered["units"]
    return {"period": period, "units": units, "covered": covered, "cents": price(terms(db, tenant, period, row["plan"]), units - covered), "plan": row["plan"]}
