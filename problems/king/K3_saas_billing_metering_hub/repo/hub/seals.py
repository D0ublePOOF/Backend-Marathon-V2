from seal_evidence import audit
from seal_store import get, save
from summary import summary


def command(db, tenant, operation, data):
    period, ident = data['period'], data['seal']
    old = get(db, tenant, ident)
    if old is not None:
        return 200, old
    if operation == 'seal_fetch':
        return 404, {'error': 'seal'}
    balance, entries = audit(db, tenant, period)
    statement = {'period': period, 'seal': ident, 'invoice': data['invoice'], 'balance': balance,
                 'cents': summary(db, tenant, period)['cents'], 'postings': entries}
    save(db, tenant, period, ident, statement)
    return 201, statement
