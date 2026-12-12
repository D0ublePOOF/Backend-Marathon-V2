import json
from core import plans, traffic
from core.errors import DomainError
from . import storage, view


def approve(db, native, tenant, head, body):
    ticket = body["sample"]
    request = body["request"]
    witness = body["witness"]
    if type(body["expect"]) is not int:
        raise DomainError("invalid_sample_spec", 422)
    signature = storage.encode([ticket, witness])
    previous = storage.prior(db, tenant, request)
    if previous is not None:
        if previous["identity"] != signature:
            raise DomainError("request_conflict")
        return json.loads(previous["reply"])
    saved = view.required(db, tenant, ticket)
    if saved["witness"] != witness:
        raise DomainError("witness_mismatch")
    if storage.approved(db, tenant, ticket):
        raise DomainError("sample_used")
    if body["expect"] != head["generation"] or saved["target"] != head["generation"]:
        raise DomainError("stale_generation")
    result = traffic.rollout(head, {"release": head["candidate"], "weight": saved["next_weight"]})
    plans.append(db, tenant, "sampleApproval", result)
    reply = {"ticket": ticket, "plan": result, "witness": witness}
    storage.complete(db, tenant, ticket, request, signature, reply)
    return reply
