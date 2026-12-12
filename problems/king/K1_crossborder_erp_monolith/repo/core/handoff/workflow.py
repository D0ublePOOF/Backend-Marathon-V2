from hmac import compare_digest

from . import store
from .composition import freeze
from .manifest import records
from .output import view
from .verify import verify
from .wire import keys, note, stamp
from ..clearance.evidence_frames import certificate
from ..clearance.read import read as packet_view
from ..closeout.station import station
from ..errors import DomainError
from ..recount.output import view as recount_view
from ..recount.validate import expected_revision


def _freeze(db,engine,body,tenant,key):
    packet, recount = body['packet'],body['recount']
    wanted = expected_revision(body)
    prior = store.get(db,tenant,key)
    if prior:
        if (prior['packet'],prior['recount'],prior['revision']) != (packet,recount,wanted):
            raise DomainError('handoff_conflict')
        return view(db,tenant,key)
    source = packet_view(db,tenant,packet)
    counted = recount_view(db,(tenant,packet,recount))
    if source['state'] != 'sealed' or counted['state'] not in ('matched','differences'):
        raise DomainError('handoff_not_ready')
    if source['revision'] != wanted or counted['revision'] != wanted:
        raise DomainError('handoff_conflict')
    archived, rows = records(db,tenant,packet)
    if certificate(engine,tenant,packet,wanted,[(row['bucket'],row['record']) for row in rows]) != archived:
        raise DomainError('inconsistent_handoff')
    verify(engine,tenant,source,counted,rows)
    document = freeze(source,counted,rows,archived)
    digest = certificate(engine,tenant,[packet,recount,key],wanted,[document[name] for name in
                         ('packet','recount','evidence_digest','counts')] + rows)
    store.new(db,tenant,key,packet,recount,wanted,digest,document,station(body))
    return view(db,tenant,key)


def _ack(db,body,tenant,key):
    head = store.get(db,tenant,key)
    if not head:
        raise DomainError('unknown_handoff',404)
    revision, digest = stamp(body)
    comment = note(body)
    if revision != head['revision'] or not compare_digest(digest,head['digest']):
        raise DomainError('handoff_conflict')
    prior = store.ack(db,tenant,key)
    if prior:
        if prior['note'] != comment:
            raise DomainError('handoff_conflict')
        return view(db,tenant,key)
    store.confirm(db,tenant,key,revision,digest,comment,station(body))
    return view(db,tenant,key)


def dispatch(db,engine,action,body,revision):
    tenant,key = keys(body)
    if action == 'handoff-freeze':
        return _freeze(db,engine,body,tenant,key)
    if action == 'handoff-ack':
        return _ack(db,body,tenant,key)
    return view(db,tenant,key)
