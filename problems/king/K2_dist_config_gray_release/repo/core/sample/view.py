import json
from core.errors import DomainError
from . import storage


def required(db, tenant, ticket):
    saved = storage.find(db, tenant, ticket)
    if saved is None:
        raise DomainError("unknown_sample", 404)
    return saved


def inspect(db, tenant, ticket):
    saved = required(db, tenant, ticket)
    indexed = storage.projection(db, tenant, ticket)
    approved = storage.approved(db, tenant, ticket)
    return {"ticket": ticket, "target": saved["target"], "weight": saved["next_weight"],
            "witness": saved["witness"], "entries": json.loads(indexed["entries"]),
            "approval": json.loads(approved["reply"]) if approved else None,
            "rebuilds": indexed["rebuilds"]}
