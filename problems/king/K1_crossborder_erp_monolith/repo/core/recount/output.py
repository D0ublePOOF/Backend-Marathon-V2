from ..errors import DomainError
from . import store


def view(db, scope):
    row = store.get(db,scope)
    if row is None:
        raise DomainError('unknown_recount',404)
    keys = ('packet','recount','revision','digest','state','total_expected','total_observed')
    return {**{key:row[key] for key in keys},'rows':store.lines(db,scope)}
