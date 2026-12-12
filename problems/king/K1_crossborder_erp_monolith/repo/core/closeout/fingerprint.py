import json
from ..errors import DomainError


def signature(revision, operations):
    if type(revision) is not int or not 0 <= revision <= 9007199254740991:
        raise DomainError("invalid_closeout_revision", 422)
    return json.dumps([revision, operations], ensure_ascii=True, separators=(",", ":"))
