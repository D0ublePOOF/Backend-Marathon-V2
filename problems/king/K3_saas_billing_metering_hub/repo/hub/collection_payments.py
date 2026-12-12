import json


def find(db, tenant, payment):
    return db.execute("SELECT * FROM collection_payment WHERE tenant=? AND reference=?",
                      (tenant, payment)).fetchone()


def for_plan(db, tenant, plan):
    return db.execute("SELECT reference, minor, reversed FROM collection_payment "
                      "WHERE tenant=? AND plan=? ORDER BY sequence", (tenant, plan))


def add(db, tenant, reference, plan, amount, receipt):
    db.execute("INSERT OR REPLACE INTO collection_payment(tenant,reference,plan,minor,receipt) VALUES(?,?,?,?,?)",
               (tenant, reference, plan, amount, json.dumps(receipt)))


def reverse(db, tenant, reference):
    db.execute("DELETE FROM collection_payment WHERE tenant=? AND reference=?",
               (tenant, reference))
