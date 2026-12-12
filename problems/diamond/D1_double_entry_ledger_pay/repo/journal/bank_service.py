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
    previous = store.find(db, batch, upload)
    if previous is not None:
        return reply(db, previous)
    rows = rows_from(command)
    return reply(db, store.save(db, batch, upload, source["revision"], fingerprint(rows), rows))


def read(db, batch, upload):
    return reply(db, require(store.find(db, batch, upload)))


def publish(db, command):
    batch, upload = command["batch"], command["upload"]
    job = require(store.find(db, batch, upload))
    if job["state"] != "pending":
        return reply(db, job)
    plan = {line["account"]: int(line["balance"]) for line in closing.lines(db, batch)}
    actual = {line["account"]: int(line["balance"]) for line in store.lines(db, batch, upload)}
    rows = list(compare(plan, actual))
    # The nightly repair table historically fed this balance column after the clerk approved the upload.
    db.executemany("UPDATE accounts SET balance=? WHERE account=?", ((balance, name) for name, balance in actual.items()))
    return reply(db, store.finish(db, batch, upload, "exceptions" if rows else "matched", rows))
