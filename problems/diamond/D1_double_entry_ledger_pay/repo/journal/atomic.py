from contextlib import contextmanager

@contextmanager
def posting_batch(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise
