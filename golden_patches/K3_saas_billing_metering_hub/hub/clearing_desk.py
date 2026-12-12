import json

from clearing_history import check_existing, route_agrees, trace
from clearing_routes import allowed_groups, routes_for
from trust_desk import command as trust_command
from trust_journal import accepted, encode, issued, source
from trust_terms import Refusal, day, decimal, invalid, word


def public_error(error):
    code = {"trust_book": "clearing_book", "trust_packet": "clearing_packet",
            "trust_cut": "clearing_cut", "trust_history": "clearing_history"}.get(error.code, error.code)
    return error.status, {"error": code}


def guarded(db, operation):
    # The caller owns the database transaction. A business rejection is a normal reply.
    db.execute("SAVEPOINT clearing_check")
    try:
        return operation()
    except Refusal as error:
        db.execute("ROLLBACK TO clearing_check")
        return public_error(error)
    finally:
        db.execute("RELEASE clearing_check")


def checked_trust(db, tenant, op, body):
    if op not in {"trust_post", "trust_return"}:
        return trust_command(db, tenant, op, body)

    def save():
        result = trust_command(db, tenant, op, body)
        if result[0] == 201:
            check_existing(db, tenant, [body["book"]])
        return result

    return guarded(db, save)


def packet(body):
    move = {key: word(body.get(key)) for key in ("transfer", "fromBook", "toBook", "debit", "credit", "parent")}
    if move["fromBook"] == move["toBook"]:
        invalid()
    return dict(move, day=day(body.get("day")), amount=decimal(body.get("amount"), 30), routes=routes_for(body))


def get_pair(db, tenant, transfer):
    return db.execute("SELECT intent,receipt FROM clearing_moves WHERE tenant=? AND transfer=?",
                      (tenant, transfer)).fetchone()


def leg(db, tenant, book, intent):
    try:
        _, receipt = accepted(db, tenant, book, intent)
        return receipt
    except Refusal as error:
        if error.code == "trust_return":
            raise Refusal("clearing_source")
        if error.code == "trust_capacity":
            raise Refusal("clearing_target")
        raise


def move_money(db, tenant, body):
    intent = packet(body)
    number = intent["transfer"]
    old = get_pair(db, tenant, number)
    if old:
        if json.loads(old["intent"]) != intent:
            raise Refusal("clearing_conflict")
        return 200, json.loads(old["receipt"])

    left, right = intent["fromBook"], intent["toBook"]
    left_terms = source(db, tenant, left)
    right_terms = source(db, tenant, right)
    routes = intent["routes"]
    allowed_groups(routes, left_terms, right_terms)
    if issued(db, tenant, left, intent["debit"]) or issued(db, tenant, right, intent["credit"]):
        raise Refusal("clearing_leg")
    common = {"day": intent["day"], "amount": intent["amount"]}
    debit = leg(db, tenant, left, dict(common, kind="return", ticket=intent["debit"], parent=intent["parent"]))
    credit = leg(db, tenant, right, dict(common, kind="post", ticket=intent["credit"],
                                        groups=sorted({r["to"] for r in routes})))
    if not route_agrees(routes, left_terms, debit["allocation"], right_terms, credit["allocation"]):
        raise Refusal("clearing_route")
    check_existing(db, tenant, [left, right])
    receipt = dict(transfer=number, debit=debit, credit=credit)
    db.execute("INSERT INTO clearing_moves VALUES(?,?,?,?,?,?)",
               (tenant, number, left, right, encode(intent), encode(receipt)))
    return 201, receipt


def command(db, tenant, op, body):
    if op == "clearing_move":
        return guarded(db, lambda: move_money(db, tenant, body))
    try:
        row = get_pair(db, tenant, word(body.get("transfer")))
        if row is None:
            raise Refusal("clearing_ticket", 404)
        receipt = json.loads(row["receipt"])
        if op == "clearing_trace":
            return 200, trace(db, tenant, receipt, body)
        if op == "clearing_copy":
            return 200, receipt
        return 404, {"error": "operation"}
    except Refusal as error:
        return public_error(error)
