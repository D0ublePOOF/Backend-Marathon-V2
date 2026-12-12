from sql_loader import queries
from errors import Rejected

Q = queries("close_ledger")


def scope(db, batch):
    row = db.execute(Q["scope"], (batch,)).fetchone()
    if row is None:
        raise Rejected("MISSING")
    return row


def rows(db, after, through, limit):
    return db.execute(Q["page"], (after, through, limit)).fetchall()


def voucher(db, ref, through):
    return db.execute(Q["voucher"], (ref, through)).fetchone()


def legs(db, ref):
    return db.execute(Q["legs"], (ref,)).fetchall()


def totals(db, revision):
    return db.execute(Q["daily_counts"], (revision,)).fetchone()
