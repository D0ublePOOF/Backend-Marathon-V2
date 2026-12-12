from handoff_insert import create
from handoff_lookup import lookup


def command(db, tenant, op, data):
    old = lookup(db,tenant,data['manifest'])
    if old is not None:
        return 200, old[1]
    if op == 'handoff_export':
        return 404, {'error':'manifest'}
    return create(db, tenant, data)
