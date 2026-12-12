import json


def lookup(db, tenant, ticket, body):
    stored = db.execute("SELECT answer FROM maintenance_receipt WHERE tenant=? AND ticket=?",
                        (tenant, ticket)).fetchone()
    if stored is not None:
        return 200, json.loads(stored["answer"])


def save(db, tenant, ticket, body, answer):
    db.execute("INSERT INTO maintenance_receipt VALUES(?,?,?,?)", (tenant, ticket, "nightly", json.dumps(answer)))
