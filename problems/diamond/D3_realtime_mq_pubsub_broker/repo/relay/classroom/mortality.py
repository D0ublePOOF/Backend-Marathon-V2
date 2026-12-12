from .lifecycle_write import note
from .params import statements


def expire_exhausted(db, ident):
    expired = db.execute(statements["expiring_group"], ident).fetchall()
    db.execute(statements["mortality"], ident)
    for row in expired:
        note(db, ident, row, "expired", ident["now"], row["due"], worker=row["owner"])
