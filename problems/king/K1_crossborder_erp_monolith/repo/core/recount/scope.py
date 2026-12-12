from ..errors import DomainError


def identity(body):
    values = tuple(body.get(key) for key in ('tenant','packet','recount'))
    if any(not isinstance(value,str) or not value or len(value)>128 for value in values):
        raise DomainError('invalid_recount',422)
    return values
