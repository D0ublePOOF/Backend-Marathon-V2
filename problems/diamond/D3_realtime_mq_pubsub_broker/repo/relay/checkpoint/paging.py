from .store import SQL,find
from .observe import observed


def page(db, request):
    saved = find(db,request) or {"now":0}
    rows = [observed(row,saved["now"]) for row in db.execute(SQL["observe"],request)]
    return {"rows":rows[:request["limit"]],"next":len(rows) or None}


def list_marks(db, request):
    import json
    marks = [json.loads(r[0]) for r in db.execute(SQL["marks"],{**request,"after":0,"take":request["limit"]})]
    return {"marks":marks,"next":len(marks) or None}
