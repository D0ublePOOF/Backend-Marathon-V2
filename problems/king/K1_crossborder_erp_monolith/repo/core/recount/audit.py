from .sql import query
from ..closeout.station import station


def append(db, scope, kind, body, revision):
    query(db,'audit',*scope,kind,station(body),revision)


def events(db,scope):
    return [dict(row) for row in query(db,'events',*scope)]
