import json
from errors import Disposition
from . import slips, store
from .params import ATTEMPTS, scope, statements
from .lifecycle_write import note


def choose(row, result):
    if result == "delivered":
        return "done"
    if row["attempts"] >= ATTEMPTS:
        return "dead"
    return "ready"


def settle(db, command):
    ident = scope(command)
    row = store.delivery(db, ident, command["key"])
    if row is None:
        raise Disposition("MISSING")
    key = {"seq": row["seq"], "subscriber": ident["subscriber"], "token": command["receipt"]}
    previous = slips.get(db, key)
    if previous is not None:
        return json.loads(previous["result"])
    if row["state"] != "leased" or row["owner"] != command["worker"]:
        raise Disposition("STALE")
    state = choose(row, command["result"])
    db.execute(statements["settle"], {**key, "worker": command["worker"], "state": state,
                                     "generation": row["generation"], "attempt": row["attempts"], "now": command["now"]})
    outcome = {"state": state, "due": row["due"]}
    if state == "done":
        note(db, ident, row, "settled", command["now"], row["due"], worker=command["worker"])
    slips.remember(db, key, command, row, outcome)
    return outcome
