from core import plans
from core.errors import DomainError
from . import engine, packet, storage


def compute(native, plan, spec):
    stamp, choices = engine.evaluate(native, plan, spec["weight"], spec["roster"])
    return stamp, [{"subject": who, "bucket": bucket, "candidate": candidate}
                   for who, (bucket, candidate) in zip(spec["roster"], choices)]


def stage(db, native, tenant, head, body):
    spec = packet.sample_packet(body)
    ticket = body["request"]
    previous = storage.find(db, tenant, ticket)
    if previous:
        return {"ticket": ticket, "target": previous["target"], "weight": previous["next_weight"], "witness": previous["witness"]}
    captured = plans.at(db, tenant, min(spec["target"], head["generation"]))
    witness, entries = compute(native, head, spec)
    storage.reserve(db, tenant, ticket, captured["generation"], spec["weight"], storage.encode(spec), spec, witness)
    storage.store_index(db, tenant, ticket, witness, entries, 0)
    return {"ticket": ticket, "target": captured["generation"], "weight": spec["weight"], "witness": witness}
