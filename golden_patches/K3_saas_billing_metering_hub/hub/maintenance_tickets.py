import json


def signature(body):
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def lookup(db, tenant, ticket, body):
    stored = db.execute("SELECT signature,answer FROM maintenance_receipt WHERE tenant=? AND ticket=?",
                        (tenant, ticket)).fetchone()
    if stored is None:
        return None
    if stored["signature"] != signature(body):
        return 409, {"error": "review_conflict"}
    return 200, json.loads(stored["answer"])


def save(db, tenant, ticket, body, answer):
    db.execute("INSERT INTO maintenance_receipt VALUES(?,?,?,?)",
               (tenant, ticket, signature(body), json.dumps(answer)))
