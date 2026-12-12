from sql_loader import queries

Q = queries("statements")
def find(db, ref):
    return db.execute(Q["voucher"], (ref,)).fetchone()

def reserve(db, ref, kind, src, dst, amount, fee, origin=None):
    db.execute(Q["reserve"], (ref, kind, src, dst, amount, fee, origin))

def receipt(ref):
    return {"ref": ref}
