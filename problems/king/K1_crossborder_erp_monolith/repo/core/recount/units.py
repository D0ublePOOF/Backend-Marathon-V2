import re
from ..errors import DomainError


def units(raw):
    if not isinstance(raw,str) or not re.fullmatch('[0-9]{1,19}',raw) or int(raw) >= 2**63:
        raise DomainError('invalid_recount',422)
    return int(raw)
