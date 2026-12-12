from errors import Rejected
from legs import source_legs
from vouchers import find

def _totals(entries):
    result = {}
    for account, delta in entries:
        result[account] = result.get(account, 0) + delta
    return result

def validate_reversal(db, origin, undo):
    original = find(db, origin)
    reversal = find(db, undo)
    if not original or not reversal or reversal["origin"] != origin:
        raise Rejected("INVARIANT")
    original_legs = source_legs(db, origin)
    reversal_legs = source_legs(db, undo)
    if not original_legs or sum(delta for _, delta in original_legs) != 0:
        raise Rejected("INVARIANT")
    expected = _totals((account, -delta) for account, delta in original_legs)
    actual = _totals(reversal_legs)
    if expected != actual or sum(actual.values()) != 0:
        raise Rejected("INVARIANT")
    accounts = tuple(expected)
    for account in accounts:
        row = db.execute("SELECT balance FROM accounts WHERE account=?", (account,)).fetchone()
        if row is None or row["balance"] < 0:
            raise Rejected("FUNDS")
    if reversal["kind"] != "R" or reversal["amount"] != original["amount"]:
        raise Rejected("INVARIANT")
    if reversal["fee"] != original["fee"]:
        raise Rejected("INVARIANT")
    if reversal["payer"] != original["payee"]:
        raise Rejected("INVARIANT")
    if reversal["payee"] != original["payer"]:
        raise Rejected("INVARIANT")
