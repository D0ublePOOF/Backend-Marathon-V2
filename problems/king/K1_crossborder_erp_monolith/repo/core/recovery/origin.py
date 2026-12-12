from ..errors import DomainError
from .queries import one


def verify(db, tenant, closeout):
    source = one(db, "closeout", tenant, closeout)
    if source is None:
        raise DomainError("unknown_closeout", 404)
    return source
