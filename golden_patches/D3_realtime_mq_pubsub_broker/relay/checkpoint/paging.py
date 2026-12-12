import json
from .store import SQL,header,known_group


def page(db, request):
    header(db, request)
    limit = request["limit"]
    data = db.execute(SQL["page"],{**request,"take":limit+1}).fetchall()
    rows = [json.loads(r[0]) for r in data[:limit]]
    return {"rows":rows,"next":rows[-1]["seq"] if len(data)>limit else None}


def list_marks(db, request):
    known_group(db, request)
    limit = request["limit"]
    data = db.execute(SQL["marks"],{**request,"take":limit+1}).fetchall()
    marks = [json.loads(r[0]) for r in data[:limit]]
    return {"marks":marks,"next":marks[-1]["ordinal"] if len(data)>limit else None}
