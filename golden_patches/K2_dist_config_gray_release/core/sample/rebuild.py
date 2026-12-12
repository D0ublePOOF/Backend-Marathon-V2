import json
from core import plans
from core.errors import DomainError
from . import intake, storage, view


def rebuild(db, native, tenant, head, body):
    ticket = body["sample"]
    saved = view.required(db, tenant, ticket)
    if body["witness"] != saved["witness"]:
        raise DomainError("witness_mismatch")
    spec = json.loads(saved["packet"])
    captured = plans.at(db, tenant, saved["target"])
    witness, entries = intake.compute(native, captured, spec)
    if witness != saved["witness"]:
        raise DomainError("inconsistent_sample", 503)
    current = storage.projection(db, tenant, ticket)
    if current["stamp"] != witness or json.loads(current["entries"]) != entries:
        storage.store_index(db, tenant, ticket, witness, entries, current["rebuilds"] + 1)
    return view.inspect(db, tenant, ticket)
