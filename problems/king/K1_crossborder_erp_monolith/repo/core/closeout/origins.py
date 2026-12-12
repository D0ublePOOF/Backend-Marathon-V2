from ..errors import DomainError
from .queries import many, one


def shipment(db, tenant, ref, destination):
    returned = one(db, "origin", tenant, ref)
    if returned is None:
        raise DomainError("unknown_return", 404)
    if one(db, "prior", tenant, ref):
        raise DomainError("return_already_settled")
    if one(db, "depot", tenant, destination) is None:
        raise DomainError("unknown_dock", 404)
    return returned, many(db, "put_away", tenant, ref)
