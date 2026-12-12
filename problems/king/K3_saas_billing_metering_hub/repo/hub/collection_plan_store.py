import json


def find(db, tenant, key):
    return db.execute("SELECT * FROM collection_plan WHERE tenant=? AND plan=?", (tenant, key)).fetchone()


def for_invoice(db, tenant, invoice):
    return db.execute("SELECT plan FROM collection_plan WHERE tenant=? AND invoice=?", (tenant, invoice)).fetchone()


def add(db, tenant, key, invoice, signature, receipt):
    db.execute("INSERT OR REPLACE INTO collection_plan(tenant,plan,invoice,signature,receipt) VALUES(?,?,?,?,?)",
               (tenant, key, invoice, signature, json.dumps(receipt)))
