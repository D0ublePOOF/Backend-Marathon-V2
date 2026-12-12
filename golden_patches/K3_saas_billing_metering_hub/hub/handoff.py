from handoff_insert import create
from handoff_lookup import lookup
from handoff_sign import canonical


def command(db, tenant, op, data):
    old = lookup(db,tenant,data['manifest'])
    if old is not None:
        signature, result = old
        if op == 'handoff_export' or signature == canonical(data):
            return 200, result
        return 409, {'error':'manifest_conflict'}
    if op == 'handoff_export':
        return 404, {'error':'manifest'}
    return create(db, tenant, data)
