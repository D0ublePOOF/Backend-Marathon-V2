from ..recount.validate import expected_revision, provided_digest
from ..errors import DomainError


def keys(body):
    tenant = body.get('tenant')
    key = body.get('handoff')
    if any(not isinstance(a,str) or not a or len(a)>128 for a in (tenant,key)):
        raise DomainError('invalid_handoff',422)
    return tenant,key


def stamp(body):
    return expected_revision(body), provided_digest(body)


def note(body):
    value = body.get('note','')
    if not isinstance(value,str) or len(value)>240 or '\x00' in value:
        raise DomainError('invalid_handoff_note',422)
    return value
