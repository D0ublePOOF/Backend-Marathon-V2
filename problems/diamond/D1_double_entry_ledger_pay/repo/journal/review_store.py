from sql_loader import queries

Q = queries("review_sql")


def _values(cmd, revision, digest):
    return cmd["batch"], cmd["upload"], cmd["review"], revision, cmd["comment"], digest


def get(db, batch, upload):
    return db.execute(Q["head"], (batch, upload)).fetchone()


def insert(db, command, revision, digest, dispositions):
    db.execute(Q["save"], _values(command, revision, digest))
    db.executemany(Q["line"], ((command["batch"], command["upload"], account, decision)
                              for account, decision in dispositions))
    return get(db, command["batch"], command["upload"])


def revise(db, command, revision, digest, dispositions):
    db.execute(Q["clear"], (command["batch"], command["upload"]))
    db.execute(Q["replace"], _values(command, revision, digest))
    db.executemany(Q["line"], ((command["batch"], command["upload"], account, decision)
                              for account, decision in dispositions))
    return get(db, command["batch"], command["upload"])


def lines(db, batch, upload):
    return [dict(row) for row in db.execute(Q["rows"], (batch, upload))]
