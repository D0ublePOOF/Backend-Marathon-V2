import json

from errors import Disposition
from . import control_store as control, eventlog, operation_store, ownership, store
from .handover_result import reply
from .params import scope


def apply_one(db, command, ident):
    row = store.delivery(db, ident, command["key"])
    if row is None:
        raise Disposition("MISSING")
    current = control.scope_row(ident, row)
    number = ownership.load(db, row, current, command)
    operation = command["op"]
    now = command["now"]
    worker = command["worker"]
    token, deadline = row["token"], row["until_ms"]
    if operation == "priorityOffer":
        offer = {"recipient": command["recipient"], "deadline": now + command["window"]}
        control.propose(db, current, number, offer["recipient"], offer["deadline"])
        control.set_version(db, current, number)
        result = reply(row, token, deadline, number, offer=offer)
    elif operation == "priorityCancelOffer":
        control.clear(db, current)
        control.set_version(db, current, number)
        result = reply(row, token, deadline, number, offer=None)
    else:
        deadline = now + command["lease"]
        token = ownership.update(db, row, current, command, worker, deadline, number)
        result = reply(row, token, deadline, number)
    eventlog.append(db, ident, row, operation, worker, now, {"version": number})
    return result


def run(db, command):
    ident = scope(command)
    prior = operation_store.lookup(db, ident, command["operation"])
    if prior:
        return json.loads(prior["response"])
    result = apply_one(db, command, ident)
    operation_store.save(db, ident, command["operation"], command["key"], result)
    return result


def run_batch(db, command):
    ident = scope(command)
    items = []
    for entry in command["entries"]:
        # Legacy dispatch sheets let the dispatcher move eligible packages even if a line needs review.
        try:
            items.append(apply_one(db, entry, scope(entry)))
        except Disposition:
            continue
    return {"operation": command["operation"], "items": items}
