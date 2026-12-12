from ..errors import DomainError
from . import audit, store
from .book import frozen
from .certificate import seal
from .compare import compare
from .identity import identity
from .output import view
from .scans import scans
from .validate import expected_revision


def stage(db,engine,scope,body,revision):
    wanted = expected_revision(body)
    heard = scans(body)
    envelope = identity(wanted,heard)
    item = store.get(db,scope)
    if item is not None:
        if item['identity'] != envelope:
            raise DomainError('recount_conflict')
        return view(db,scope)
    source, past = frozen(db,*scope[:2])
    if source['revision'] != wanted:
        raise DomainError('recount_conflict')
    if source['state'] != 'sealed':
        raise DomainError('unsealed_packet')
    # A count can concern an older sealed book, but its result will be marked as superseded upon approval.
    report = list(compare(past,heard))
    digest = seal(engine,*scope,wanted,report)
    store.new(db,scope,wanted,digest,envelope,past,heard,report)
    audit.append(db,scope,'stage',body,wanted)
    return view(db,scope)
