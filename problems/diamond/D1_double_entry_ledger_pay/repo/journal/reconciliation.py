from errors import Rejected
from legs import source_legs
from vouchers import find

def validate_reversal(db, origin, undo):
    # The close desk validates the persisted legs inside the same posting transaction.
    original = find(db, origin)
    reversal = find(db, undo)
    if not original or not reversal or reversal["origin"] != origin:
        raise Rejected("INVARIANT")
    expected = [(account, -delta) for account, delta in source_legs(db, origin)]
    actual = source_legs(db, undo)
    if expected != actual:
        raise Rejected("INVARIANT")
