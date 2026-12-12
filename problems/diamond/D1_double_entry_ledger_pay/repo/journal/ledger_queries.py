from sql_loader import queries
from errors import Rejected

Q = queries("close_ledger")


def scope(db, batch):
    row = db.execute(Q["scope"], (batch,)).fetchone()
    if row is None:
        raise Rejected("MISSING")
    return row


def rows(db, after, limit):
    return db.execute(Q["live_page"], (after, limit)).fetchall()


def voucher(db, ref):
    return db.execute(Q["live_voucher"], (ref,)).fetchone()


def legs(db, ref):
    return db.execute(Q["legs"], (ref,)).fetchall()


def totals(db, revision):
    return db.execute(Q["daily_counts"], (revision,)).fetchone()
