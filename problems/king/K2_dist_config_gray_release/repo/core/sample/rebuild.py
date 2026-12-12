import json
from . import intake, storage, view


def rebuild(db, native, tenant, head, body):
    ticket = body["sample"]
    saved = view.required(db, tenant, ticket)
    current = storage.projection(db, tenant, ticket)
    spec = json.loads(saved["packet"])
    witness, entries = intake.compute(native, head, spec)
    storage.store_index(db, tenant, ticket, witness, entries, current["rebuilds"] + 1)
    return view.inspect(db, tenant, ticket)
