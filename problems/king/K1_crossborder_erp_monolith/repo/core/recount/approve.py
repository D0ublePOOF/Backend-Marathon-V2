from hmac import compare_digest
from ..errors import DomainError
from . import audit, store
from .output import view
from .validate import expected_revision, provided_digest


def approve(db,scope,body,revision):
    wanted = expected_revision(body)
    supplied = provided_digest(body)
    row = store.get(db,scope)
    if row is None:
        raise DomainError('unknown_recount',404)
    if row['revision'] != wanted or not compare_digest(row['digest'],supplied):
        raise DomainError('recount_conflict')
    if row['state'] != 'review':
        return view(db,scope)
    if revision != wanted:
        state = 'superseded'
    else:
        state = 'differences' if store.count(db,scope) else 'matched'
    store.finish(db,scope,state)
    audit.append(db,scope,'approve',body,wanted)
    return view(db,scope)
