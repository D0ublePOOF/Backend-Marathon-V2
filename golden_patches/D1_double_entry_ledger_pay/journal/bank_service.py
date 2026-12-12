from bank_differences import compare
from bank_digest import fingerprint
from bank_rows import rows_from
from bank_view import reply
import bank_store as store
import close_store as closing
from errors import Rejected


def require(row):
    if row is None:
        raise Rejected("MISSING")
    return row


def stage(db, command):
    batch, upload = command["batch"], command["upload"]
    source = require(closing.lookup(db, batch))
    rows = rows_from(command)
    document = fingerprint(rows)
    previous = store.find(db, batch, upload)
    if previous is not None:
        if previous["digest"] != document:
            raise Rejected("CONFLICT")
        return reply(db, previous)
    return reply(db, store.save(db, batch, upload, source["revision"], document, rows))


def read(db, batch, upload):
    return reply(db, require(store.find(db, batch, upload)))


def publish(db, command):
    batch, upload = command["batch"], command["upload"]
    job = require(store.find(db, batch, upload))
    if command.get("revision") != str(job["revision"]):
        raise Rejected("CONFLICT")
    if job["state"] != "pending":
        return reply(db, job)

    snapshot = require(closing.lookup(db, batch))
    if snapshot["state"] == "superseded" or closing.watermark(db) != job["revision"]:
        return reply(db, store.finish(db, batch, upload, "superseded", ()))
    if snapshot["state"] == "pending":
        raise Rejected("PENDING")

    plan = {line["account"]: int(line["balance"]) for line in closing.lines(db, batch)}
    actual = {line["account"]: int(line["balance"]) for line in store.lines(db, batch, upload)}
    rows = list(compare(plan, actual))
    return reply(db, store.finish(db, batch, upload, "exceptions" if rows else "matched", rows))
