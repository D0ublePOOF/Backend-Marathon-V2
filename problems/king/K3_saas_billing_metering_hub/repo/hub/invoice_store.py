def find(db, tenant, invoice):
    return db.execute("SELECT * FROM invoice WHERE tenant=? AND id=?", (tenant, invoice)).fetchone()


def active_in_period(db, tenant, period):
    return db.execute("SELECT * FROM invoice WHERE tenant=? AND period=? AND voided=0",
                      (tenant, period)).fetchone()


def create(db, tenant, invoice, period, amount):
    db.execute("INSERT INTO invoice(tenant,id,period,amount,voided) VALUES(?,?,?,?,0)",
               (tenant, invoice, period, amount))


def mark_void(db, tenant, invoice):
    db.execute("UPDATE invoice SET voided=1 WHERE tenant=? AND id=?", (tenant, invoice))
