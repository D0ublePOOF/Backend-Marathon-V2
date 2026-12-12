from close_projection import snapshot
from close_store import lookup, stage, watermark, finish, lines
from errors import Rejected


def reply(known, db):
    return {**dict(known), "revision": str(known["revision"]), "accounts": lines(db, known["batch"])}


def required(db, batch):
    known = lookup(db, batch)
    if known is None:
        raise Rejected("MISSING")
    return known


def preview(db, batch):
    known = lookup(db, batch)
    if known is None:
        current = watermark(db)
        totals, projection = snapshot(db)
        known = stage(db, batch, current, totals, projection)
    return reply(known, db)


def read(db, batch):
    return reply(required(db, batch), db)


def commit(db, batch, revision):
    known = required(db, batch)
    captured = str(known["revision"])
    if revision != captured:
        raise Rejected("CONFLICT")
    if known["state"] == "pending":
        new_state = "published" if watermark(db) == known["revision"] else "superseded"
        known = finish(db, batch, new_state)
    return reply(known, db)
