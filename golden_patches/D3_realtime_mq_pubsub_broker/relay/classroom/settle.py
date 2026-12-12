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


def replay(previous, row, command):
    if previous["worker"] != command["worker"] or previous["generation"] != row["generation"]:
        raise Disposition("STALE")
    if previous["disposition"] != command["result"] or previous["delay"] != command["delay"]:
        raise Disposition("CONFLICT")
    return json.loads(previous["result"])


def settle(db, command):
    ident = scope(command)
    row = store.delivery(db, ident, command["key"])
    if row is None:
        raise Disposition("MISSING")
    key = {"seq": row["seq"], "subscriber": ident["subscriber"], "token": command["receipt"]}
    previous = slips.get(db, key)
    if previous is not None:
        return replay(previous, row, command)
    state = choose(row, command["result"])
    values = {**key, "worker": command["worker"], "state": state,
              "generation": row["generation"], "attempt": row["attempts"], "now": command["now"]}
    result = db.execute(statements["settle"], values)
    if result.rowcount != 1:
        raise Disposition("STALE")
    due = row["due"]
    if state == "ready":
        due = command["now"] + command["delay"]
        store.delay(db, row["seq"], ident["subscriber"], due)
    event = {"done": "settled", "ready": "deferred", "dead": "dead"}[state]
    note(db, ident, row, event, command["now"], due, worker=command["worker"])
    outcome = {"state": state, "due": due}
    slips.remember(db, key, command, row, outcome)
    return outcome
