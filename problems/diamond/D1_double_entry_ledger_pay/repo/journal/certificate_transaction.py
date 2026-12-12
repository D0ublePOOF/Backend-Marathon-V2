from contextlib import contextmanager


@contextmanager
def consistent_read(db):
    db.execute("BEGIN")
    try:
        yield
    finally:
        db.rollback()
