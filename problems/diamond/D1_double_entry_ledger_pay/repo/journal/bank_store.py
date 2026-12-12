from sql_loader import queries

QUERY = queries("bank_sql")


def find(db, batch, upload):
    return db.execute(QUERY["find"], (batch, upload)).fetchone()


def save(db, batch, upload, revision, digest, rows):
    db.execute(QUERY["save"], (batch, upload, revision, digest))
    db.executemany(QUERY["row"], ((batch, upload, account, str(balance), position)
                                  for position, (account, balance) in enumerate(rows)))
    return find(db, batch, upload)


def lines(db, batch, upload):
    return [dict(row) for row in db.execute(QUERY["lines"], (batch, upload))]


def differences(db, batch, upload):
    return [dict(row) for row in db.execute(QUERY["report"], (batch, upload))]


def finish(db, batch, upload, state, rows):
    db.executemany(QUERY["diff"], ((batch, upload, *row) for row in rows))
    db.execute(QUERY["finish"], (state, batch, upload))
    return find(db, batch, upload)


def count(db, batch, upload):
    return db.execute(QUERY["count"], (batch, upload)).fetchone()["rows"]
