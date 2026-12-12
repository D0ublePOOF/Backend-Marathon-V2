import json
from core import plans
from core.errors import DomainError
from core.sample import storage
from . import store


def context(db, tenant, sample, checkpoint, witness):
    roster = storage.find(db, tenant, sample)
    if roster is None:
        raise DomainError("unknown_sample", 404)
    if roster["witness"] != witness:
        raise DomainError("witness_mismatch")
    restore = store.read(db, "checkpoint", tenant, checkpoint)
    if restore is None:
        raise DomainError("unknown_checkpoint", 404)
    return json.loads(roster["packet"])["roster"], restore


def review(db, tenant, ticket):
    record = store.read(db, "review", tenant, ticket)
    if record is None:
        raise DomainError("unknown_review", 404)
    return record


def at(db, tenant, source, destination):
    return plans.at(db, tenant, source), plans.at(db, tenant, destination)
