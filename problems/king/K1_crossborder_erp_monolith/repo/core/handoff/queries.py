from ..database import ROOT

SQL = {p.stem:p.read_text('utf-8') for p in (ROOT/'sql/handoff').glob('*.sql')}


def statement(db, key, *values):
    return db.execute(SQL[key],values)
