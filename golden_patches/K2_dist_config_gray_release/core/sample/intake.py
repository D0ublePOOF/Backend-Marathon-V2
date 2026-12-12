from core import plans
from core.errors import DomainError
from . import engine, packet, storage


def compute(native, plan, spec):
    witness, choices = engine.evaluate(native, plan, spec["weight"], spec["roster"])
    entries = []
    for subject, (bucket, candidate) in zip(spec["roster"], choices, strict=True):
        if candidate != (bucket < spec["weight"]):
            raise DomainError("inconsistent_sample", 503)
        entries.append({"subject": subject, "bucket": bucket, "candidate": candidate})
    return witness, entries


def check_proposal(plan, spec):
    if plan["candidate"] is None or spec["weight"] < plan["weight"]:
        raise DomainError("ineligible_sample")


def stage(db, native, tenant, head, body):
    spec = packet.sample_packet(body)
    roster = spec["roster"]
    if len(roster) != len(set(roster)):
        raise DomainError("invalid_sample_spec", 422)
    spec["roster"] = sorted(roster, key=lambda subject: subject.encode("utf-8"))
    ticket, identity = body["request"], storage.encode(spec)
    previous = storage.find(db, tenant, ticket)
    if previous is not None:
        if previous["identity"] != identity:
            raise DomainError("request_conflict")
        return public(ticket, previous["target"], previous["next_weight"], previous["witness"])
    captured = plans.at(db, tenant, spec["target"])
    check_proposal(captured, spec)
    witness, entries = compute(native, captured, spec)
    storage.reserve(db, tenant, ticket, spec["target"], spec["weight"], identity, spec, witness)
    storage.store_index(db, tenant, ticket, witness, entries, 0)
    return public(ticket, spec["target"], spec["weight"], witness)


def public(ticket, target, weight, witness):
    return {"ticket": ticket, "target": target, "weight": weight, "witness": witness}
