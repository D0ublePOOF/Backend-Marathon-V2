from .sql import query


def get(db, identity):
    return query(db,'get',*identity).fetchone()


def lines(db, identity):
    return [dict(row) for row in query(db,'rows',*identity)]


def new(db, scope, revision, digest, identity, expected, observed, report):
    query(db,'initial',*scope,revision,digest,identity,str(sum(expected.values())),str(sum(observed.values())))
    for row in report:
        query(db,'row',*scope,*row.wire())


def finish(db, scope, state):
    query(db,'finish',state,*scope)


def count(db, scope):
    return query(db,'delta',*scope).fetchone()[0]
