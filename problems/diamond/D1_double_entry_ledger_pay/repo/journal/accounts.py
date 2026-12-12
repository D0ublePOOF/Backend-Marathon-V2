from amounts import cents, LIMIT
from sql_loader import queries
from errors import Rejected

Q = queries("statements")
def row(db, account):
    record = db.execute(Q["account"], (account,)).fetchone()
    if record is None:
        raise Rejected("MISSING")
    return record

def open_account(db, command):
    acct = command["account"]
    if acct.startswith("@"):
        raise Rejected("INVALID")
    opening = cents(command["opening"])
    if db.execute(Q["account"], (acct,)).fetchone():
        raise Rejected("EXISTS")
    db.execute(Q["open_account"], (acct, opening, opening))
    return read_balance(db, acct)

def read_balance(db, acct):
    return {"balance": str(row(db, acct)["balance"])}

def apply_delta(db, account, delta):
    prior = row(db, account)["balance"]
    if prior + delta > LIMIT:
        raise Rejected("LIMIT")
    db.execute(Q["book_balance"], (delta, account))
