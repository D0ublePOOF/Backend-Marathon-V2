from . import control_store as control, store
from .params import scope
from errors import Disposition


def inspect_lease(db, command):
    ident = scope(command)
    row = store.delivery(db, ident, command["key"])
    if row is None:
        raise Disposition("MISSING")
    state = control.scope_row(ident, row)
    proposal = control.offer(db, state) if row["state"] == "leased" else None
    offer = {"recipient": proposal["recipient"], "deadline": proposal["deadline"]} if proposal else None
    return {"state": row["state"], "worker": row["owner"], "until": row["until_ms"],
            "generation": row["generation"], "attempt": row["attempts"],
            "version": control.version(db, state), "offer": offer}
