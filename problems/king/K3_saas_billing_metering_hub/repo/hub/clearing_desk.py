"""Retained two-stamp bank counter."""
import json

from trust_desk import command as trust_command


def checked_trust(db, tenant, op, body):
    return trust_command(db, tenant, op, body)


def command(db, tenant, op, body):
    move = body["transfer"]
    old = db.execute("SELECT receipt FROM clearing_moves WHERE tenant=? AND transfer=?", (tenant, move)).fetchone()
    if old:
        return 200, json.loads(old[0])
    if op != "clearing_move":
        return 404, {"error": "clearing_ticket"}
    common = {"day": body["day"], "amount": body["amount"]}
    source = {**common, "book": body["fromBook"], "ticket": body["debit"], "parent": body["parent"]}
    groups = list(dict.fromkeys(line["to"] for line in body["routes"]))
    target = {**common, "book": body["toBook"], "ticket": body["credit"], "groups": groups}
    status, debit = trust_command(db, tenant, "trust_return", source)
    if status >= 300:
        return status, debit
    status, credit = trust_command(db, tenant, "trust_post", target)
    if status >= 300:
        return status, credit
    receipt = {"transfer": move, "debit": debit, "credit": credit}
    db.execute("INSERT INTO clearing_moves VALUES(?,?,?,?,?,?)",
               (tenant, move, source["book"], target["book"], json.dumps(body), json.dumps(receipt)))
    return 201, receipt
