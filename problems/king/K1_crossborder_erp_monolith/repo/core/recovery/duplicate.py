from ..errors import DomainError
from .queries import one


def check(db, tenant, recovery, closeout, signature):
    row = one(db, "first", tenant, recovery)
    if row:
        if row["signature"] != signature:
            raise DomainError("document_conflict")
        return row
    if one(db, "by_closeout", tenant, closeout):
        raise DomainError("closeout_already_recovered")
    return None
