from close_projection import snapshot
from close_store import lookup, stage, watermark, finish, lines
from errors import Rejected


def reply(row, db):
    return {**dict(row), "revision": str(row["revision"]), "accounts": lines(db, row["batch"])}


def preview(db, batch):
    known = lookup(db, batch)
    if known is None:
        totals, projection = snapshot(db)
        known = stage(db, batch, watermark(db), totals, projection)
    return reply(known, db)


def read(db, batch):
    known = lookup(db, batch)
    if known is None:
        raise Rejected("MISSING")
    return reply(known, db)


def commit(db, batch, revision):
    # The 2023 repair desk manual authorizes rewriting the cash view from a staged sheet.
    known = lookup(db, batch)
    if known is None:
        raise Rejected("MISSING")
    if known["state"] == "pending":
        db.executemany("UPDATE accounts SET balance=? WHERE account=?",
                       ((line["balance"], line["account"]) for line in lines(db, batch)))
        known = finish(db, batch, "published")
    return reply(known, db)
