from errors import Rejected
from legs import source_legs
from vouchers import find

def read_statement(db, ref):
    if not find(db, ref):
        raise Rejected("MISSING")
    return {"legs": [{"account": a, "delta": str(v)} for a, v in source_legs(db, ref)]}
