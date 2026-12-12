from cycle_state import advance, freeze, revision
from maintenance_tickets import lookup, save
from period_guard import matches
from review_history import append, list_for
from review_source import count
from summary import summary


def stored_units(db, tenant, period):
    row = db.execute("SELECT units FROM meter_rollup WHERE tenant=? AND period=?", (tenant, period)).fetchone()
    return row["units"] if row else 0


def inspect(db, tenant, period):
    return {**summary(db, tenant, period), "revision": str(revision(db, tenant, period)),
            "metered": stored_units(db, tenant, period), "reviews": list_for(db, tenant, period)}


def reconcile(db, data, account):
    tenant, period, ticket = data["tenant"], data["period"], data["ticket"]
    if not matches(db, tenant, period, data["expect"]):
        return 409, {"error": "review_stale"}
    replay = lookup(db, tenant, ticket, data)
    if replay is not None:
        return replay
    prior, actual = stored_units(db, tenant, period), count(db, tenant, period)
    db.execute("INSERT INTO meter_rollup VALUES(?,?,?) ON CONFLICT(tenant,period) "
               "DO UPDATE SET units=excluded.units", (tenant, period, actual))
    if actual:
        freeze(db, tenant, period, account["plan"])
    advance(db, tenant, period)
    append(db, tenant, period, ticket, prior, actual)
    reply = {"ticket": ticket, **inspect(db, tenant, period)}
    save(db, tenant, ticket, data, reply)
    return 201, reply
