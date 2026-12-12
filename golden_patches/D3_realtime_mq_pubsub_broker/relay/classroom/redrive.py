from errors import Disposition
from . import store, view
from .params import scope, statements
from .lifecycle_write import note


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
    if row["generation"] != command["generation"]:
        raise Disposition("STALE")
    if row["state"] != "dead":
        raise Disposition("STATE")
    reopened = db.execute(statements["reopen"], {**ident, "seq": row["seq"]})
    if reopened.rowcount != 1:
        raise Disposition("STATE")
    generation = row["generation"] + 1
    store.delay(db, row["seq"], ident["subscriber"], command["now"])
    note(db, ident, row, "redriven", command["now"], command["now"], attempt=0, generation=generation)
    return {"generation": generation}
