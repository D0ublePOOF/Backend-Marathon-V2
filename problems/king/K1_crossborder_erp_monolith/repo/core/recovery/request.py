from ..errors import DomainError


def revision_and_reason(body):
    revision, reason = body.get("revision"), body.get("reason")
    if type(revision) is not int or not 0 <= revision <= 9007199254740991:
        raise DomainError("invalid_recovery_revision", 422)
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 250:
        raise DomainError("invalid_recovery_reason", 422)
    return revision, reason
