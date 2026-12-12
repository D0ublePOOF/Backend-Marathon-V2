from .params import statements


def scope_row(ident, row):
    return {**ident, "seq": row["seq"], "generation": row["generation"], "attempt": row["attempts"]}


def version(db, current):
    row = db.execute(statements["control"], current).fetchone()
    return row["version"] if row is not None else 0


def set_version(db, current, next_version):
    db.execute(statements["write_control"], {**current, "version": next_version})


def offer(db, current):
    return db.execute(statements["offer"], current).fetchone()


def propose(db, current, number, recipient, deadline):
    db.execute(statements["write_offer"], {**current, "version": number, "recipient": recipient, "deadline": deadline})


def clear(db, current):
    db.execute(statements["clear_offer"], current)


def conditional_lease(db, current, values):
    return db.execute(statements["transition"], {**current, **values}).rowcount == 1
