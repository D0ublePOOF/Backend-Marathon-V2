from ..errors import DomainError
from .units import units


def scans(body):
    records = body.get('lines')
    if not isinstance(records,list) or len(records) > 512:
        raise DomainError('invalid_recount',422)
    result = {}
    for line in records:
        if not isinstance(line,dict):
            raise DomainError('invalid_recount',422)
        name = line.get('warehouse')
        if not isinstance(name,str) or not name or len(name)>128 or name in result:
            raise DomainError('invalid_recount',422)
        result[name] = units(line.get('units'))
    return result
