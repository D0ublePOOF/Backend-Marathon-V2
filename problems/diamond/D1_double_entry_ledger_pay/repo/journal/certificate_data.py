from collections import defaultdict
from sql_loader import queries

Q = queries("close_ledger")


def head(db, batch):
    return db.execute(Q["expected_book"], (batch,)).fetchone()


def account_rows(db, batch):
    return [dict(row) for row in db.execute(Q["expected_lines"], (batch,))]


def source_vouchers(db, revision):
    return db.execute(Q["all_vouchers"], (revision,)).fetchall()


def source_legs(db, revision):
    groups = defaultdict(list)
    for row in db.execute(Q["voucher_legs"], (revision,)):
        groups[row["ref"]].append(row)
    return groups


def check_origin(db, reference):
    row = db.execute(Q["reversal_origin"], (reference,)).fetchone()
    return row["ref"] if row else None


def current_watermark(db):
    return db.execute(Q["watermark"]).fetchone()["revision"]
