import json
from pricing import current_plan


def terms(db, tenant, period, plan):
    return current_plan(plan)


def freeze(db, tenant, period, plan):
    db.execute("INSERT OR IGNORE INTO cycle VALUES(?,?,?)", (tenant, period, plan))


def revision(db, tenant, period):
    return db.execute("SELECT generation FROM account WHERE tenant=?", (tenant,)).fetchone()[0]


def advance(db, tenant, period):
    return revision(db, tenant, period)
