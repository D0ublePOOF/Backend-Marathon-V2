from cycle_state import revision


def append(db, tenant, period, ticket, prior, actual):
    db.execute("INSERT INTO billing_review(tenant,period,revision,ticket,prior_units,actual_units) "
               "VALUES(?,?,?,?,?,?)", (tenant, period, revision(db, tenant, period), ticket, prior, actual))


def list_for(db, tenant, period):
    return [dict(row) for row in db.execute(
        "SELECT revision,ticket,prior_units,actual_units FROM billing_review "
        "WHERE tenant=? AND period=? ORDER BY id", (tenant, period))]
