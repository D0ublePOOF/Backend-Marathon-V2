import json
from core import plans, traffic
from core.errors import DomainError
from . import storage, view


def approve(db, native, tenant, head, body):
    ticket = body["sample"]
    saved = view.required(db, tenant, ticket)
    if body["expect"] != head["generation"]:
        raise DomainError("stale_generation")
    previous = storage.prior(db, tenant, body["request"])
    if previous:
        return json.loads(previous["reply"])
    if storage.approved(db, tenant, ticket):
        raise DomainError("sample_used")
    result = traffic.rollout(head, {"release": head["candidate"], "weight": saved["next_weight"]})
    plans.append(db, tenant, "sampleApproval", result)
    reply = {"ticket": ticket, "plan": result, "witness": saved["witness"]}
    storage.complete(db, tenant, ticket, body["request"], ticket, reply)
    return reply
