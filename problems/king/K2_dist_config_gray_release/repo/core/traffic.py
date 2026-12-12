from . import documents
from .errors import DomainError

def percent(b):
    number = b["weight"]
    if type(number) is not int or not 0 <= number <= 10_000:
        raise DomainError("invalid_weight", 422)
    return number

def publish(db, tenant, head, b):
    weight = percent(b)
    if head["candidate"] is not None:
        raise DomainError("rollout_in_progress")
    if not isinstance(b["salt"], str) or not isinstance(b.get("label",""), str):
        raise DomainError("invalid_metadata", 422)
    revision = documents.store(db, tenant, b["config"], b.get("label",""))
    return dict(generation=head["generation"]+1, stable=revision if weight==10_000 else head["stable"],
                candidate=None if weight==10_000 else revision, weight=weight, salt=b["salt"])

def rollout(head, b):
    weight = percent(b)
    if head["candidate"] is None or head["candidate"] != b["release"]:
        raise DomainError("wrong_candidate")
    state = {**head, "weight":weight, "generation": head["generation"]+1}
    if weight == 10_000:
        state.update(stable=head["candidate"],candidate=None)
    return state
