from errors import Disposition
from . import store, view
from .params import scope, statements


def required(db, ident, command):
    row = store.delivery(db, ident, command["key"])
    if row is None:
        raise Disposition("MISSING")
    return row


def inspect(db, command):
    return view.state(required(db, scope(command), command))


def redrive(db, command):
    ident = scope(command)
    row = required(db, ident, command)
    if row["state"] != "dead":
        raise Disposition("STATE")
    db.execute(statements["reopen"], {**ident, "seq": row["seq"]})
    return {"generation": row["generation"] + 1}
