import re
from ..errors import DomainError


def expected_revision(body):
    value = body.get('revision')
    if type(value) is not int or not 0 <= value <= 9007199254740991:
        raise DomainError('invalid_recount_revision',422)
    return value


def provided_digest(body):
    value = body.get('digest')
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):
        raise DomainError('invalid_recount_digest',422)
    return value
