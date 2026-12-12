from . import plans
from .errors import DomainError

def rewind(db, tenant, head, target):
    if type(target) is not int or not 0 <= target < head["generation"]:
        raise DomainError("unknown_generation", 404)
    previous = plans.at(db, tenant, target)
    return {**previous, "generation":head["generation"]+1, "weight":head["weight"]}
