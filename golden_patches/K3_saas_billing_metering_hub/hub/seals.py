from pathlib import Path

from cycle_state import revision
from seal_evidence import audit
from seal_store import read, save, signature
from summary import summary
from register_channel import RegisterInputError

ACTIVE = Path('db/seals/active.sql').read_text(encoding='utf-8')


def command(db, tenant, operation, data):
    period, ident = data['period'], data['seal']
    old = read(db, tenant, ident)
    if operation == 'seal_fetch':
        if old is None or old[0] != period:
            return 404, {'error': 'seal'}
        return 200, old[2]
    if old is not None:
        if old[1] != signature(data):
            return 409, {'error': 'seal_conflict'}
        return 200, old[2]
    current = revision(db, tenant, period)
    if int(data['expect']) != current:
        return 409, {'error': 'seal_stale'}
    invoice = db.execute(ACTIVE, (tenant, period)).fetchone()
    if invoice is None or invoice['id'] != data['invoice']:
        return 409, {'error': 'seal_invoice'}
    try:
        balance, entries = audit(db, tenant, period)
        cycle = summary(db, tenant, period)
    except (ValueError, OverflowError, RegisterInputError):
        return 409, {'error': 'seal_evidence'}
    if cycle['cents'] != invoice['amount']:
        return 409, {'error': 'seal_evidence'}
    statement = {'period': period, 'seal': ident, 'invoice': invoice['id'], 'revision': str(current),
                 'balance': balance, 'cents': invoice['amount'], 'units': cycle['units'],
                 'covered': cycle['covered'], 'plan': cycle['plan'], 'postings': entries}
    save(db, tenant, data, statement)
    return 201, statement
