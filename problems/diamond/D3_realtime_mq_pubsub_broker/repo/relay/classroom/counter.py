from .params import statements


def position(db, scope):
    stored = db.execute(statements["cursor"], scope).fetchone()
    return stored["slot"] if stored else 0


def advance(db, scope, slot):
    db.execute(statements["advance"], {**scope, "slot": slot})
