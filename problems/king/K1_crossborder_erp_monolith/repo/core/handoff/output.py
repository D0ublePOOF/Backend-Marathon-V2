import json
from ..errors import DomainError
from . import store


def view(db,tenant,key):
    row = store.get(db,tenant,key)
    if row is None:
        raise DomainError('unknown_handoff',404)
    sign = store.ack(db,tenant,key)
    names = ('handoff','packet','recount','revision','digest','station')
    result = {name:row[name] for name in names}
    result['document'] = json.loads(row['document'])
    result['acknowledgement'] = dict(sign) if sign else None
    return result
