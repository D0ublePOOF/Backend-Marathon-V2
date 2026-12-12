from core.errors import DomainError


def sample_packet(body):
    target, weight, roster = body["target"], body["weight"], body["roster"]
    if type(target) is not int or target < 0 or type(weight) is not int or not 0 <= weight <= 10_000:
        raise DomainError("invalid_sample_spec", 422)
    if not isinstance(roster, list) or not 2 <= len(roster) <= 48:
        raise DomainError("invalid_sample_spec", 422)
    for subject in roster:
        if not isinstance(subject, str) or not subject or len(subject.encode("utf-8")) > 192:
            raise DomainError("invalid_sample_spec", 422)
    return {"target": target, "weight": weight, "roster": roster}
