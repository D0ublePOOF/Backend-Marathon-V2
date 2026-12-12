from sql_loader import queries

Q = queries("closing")


def watermark(db):
    return db.execute(Q["watermark"]).fetchone()["revision"]


def lookup(db, batch):
    return db.execute(Q["job"], (batch,)).fetchone()


def lines(db, batch):
    return [dict(row) for row in db.execute(Q["lines"], (batch,))]


def stage(db, batch, revision, totals, snapshot):
    db.execute(Q["reserve"], (batch, revision, *totals))
    db.executemany(Q["stage_line"], ((batch, *line) for line in snapshot))
    return lookup(db, batch)


def finish(db, batch, state):
    db.execute(Q["finish"], (state, batch))
    return lookup(db, batch)
