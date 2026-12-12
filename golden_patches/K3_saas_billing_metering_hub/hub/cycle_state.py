import json
from pricing import current_plan


def terms(db, tenant, period, plan):
    saved = db.execute("SELECT terms FROM cycle_terms WHERE tenant=? AND period=?", (tenant, period)).fetchone()
    if saved is not None:
        return json.loads(saved["terms"])
    return current_plan(plan)


def freeze(db, tenant, period, plan):
    inserted = db.execute("INSERT OR IGNORE INTO cycle VALUES(?,?,?)", (tenant, period, plan)).rowcount
    if inserted:
        catalog = current_plan(plan)
        snapshot = json.dumps(catalog, sort_keys=True, separators=(",", ":"))
        db.execute("INSERT INTO cycle_terms VALUES(?,?,?)", (tenant, period, snapshot))


def revision(db, tenant, period):
    row = db.execute("SELECT revision FROM period_clock WHERE tenant=? AND period=?", (tenant, period)).fetchone()
    return row["revision"] if row is not None else 0


def advance(db, tenant, period):
    db.execute("INSERT INTO period_clock VALUES(?,?,1) ON CONFLICT(tenant,period) "
               "DO UPDATE SET revision=period_clock.revision+1", (tenant, period))
    return revision(db, tenant, period)
