from accounts import row
from errors import Rejected
from legs import source_legs, write_legs
from sql_loader import queries
from vouchers import find, receipt, reserve

Q = queries("statements")
def reverse(db, command):
    origin, undo = command["ref"], command["undo"]
    original = find(db, origin)
    if not original or original["kind"] != "P":
        raise Rejected("MISSING")
    previous = find(db, undo)
    if previous:
        if previous["origin"] == origin:
            return receipt(undo)
        raise Rejected("CONFLICT")
    if db.execute(Q["reversal"], (origin,)).fetchone():
        raise Rejected("REVERSED")
    inverse = [(a, -v) for a, v in source_legs(db, origin) if a != "@fees"]
    for acct, change in inverse:
        if row(db, acct)["balance"] + change < 0:
            raise Rejected("FUNDS")
    reserve(db, undo, "R", original["payee"], original["payer"], original["amount"], original["fee"], origin)
    write_legs(db, undo, inverse)
    return receipt(undo)
