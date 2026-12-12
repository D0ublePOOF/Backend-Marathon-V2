from errors import Rejected
from sql_loader import queries

def report(db, name):
    statements = queries("reports")
    if name not in statements:
        raise Rejected("MISSING")
    cursor = db.execute(statements[name])
    return {"rows": [{key: str(row[key]) if isinstance(row[key], int) else row[key]
                      for key in row.keys()} for row in cursor]}
