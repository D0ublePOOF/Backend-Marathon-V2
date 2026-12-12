import json
from errors import Disposition
from queries import load

SQL = load("checkpoint_sql")


def encode(value):
    return json.dumps(value,ensure_ascii=False,separators=(",", ":"))


def known_group(db, request):
    if db.execute(SQL["group"],request).fetchone() is None:
        raise Disposition("MISSING")


def find(db, request):
    row = db.execute(SQL["header"],request).fetchone()
    return json.loads(row["summary"]) if row else None


def header(db, request):
    result = find(db,request)
    if result is None:
        raise Disposition("MISSING")
    return result
