from ..database import ROOT

READ = {path.stem: path.read_text('utf-8') for path in (ROOT/'sql/recount').glob('*.sql')}


def query(db, name, *params):
    return db.execute(READ[name], params)
