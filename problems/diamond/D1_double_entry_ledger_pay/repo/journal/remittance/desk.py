import json
from errors import Rejected

def dispatch(db, request):
    op = request["op"]
    if op == "remitAdvice":
        from .advice import reconcile
        return reconcile(db, request)
    if op == "remitMandate":
        plan = request.get("plan")
        result = {key: request.get(key) for key in ("plan", "merchant", "bills")}
        db.execute("INSERT OR REPLACE INTO remit_desk(kind,ticket,body) VALUES('plan',?,?)",
                   (plan, json.dumps(result)))
        return result
    if op == "remitArchive":
        result = {key: request.get(key) for key in ("tape","merchant","revision","events")}
        db.execute("INSERT OR REPLACE INTO remit_desk(kind,ticket,body) VALUES('tape',?,?)",
                   (request.get("tape"), json.dumps(result)))
        return result
    if op == "remitRead":
        return lookup(db, "roll", request.get("roll"))
    if op == "remitApply":
        from .legacy_till import balance_sheet
        plan = lookup(db, "plan", request.get("plan"))
        receipt = balance_sheet(db, plan, request)
        db.execute("INSERT OR REPLACE INTO remit_desk(kind,ticket,body) VALUES('roll',?,?)",
                   (request["roll"], json.dumps(receipt)))
        return receipt
    raise Rejected("MISSING")

def lookup(db, kind, ticket):
    row = db.execute("SELECT body FROM remit_desk WHERE kind=? AND ticket=?", (kind, ticket)).fetchone()
    if row is None:
        raise Rejected("MISSING")
    return json.loads(row[0])
