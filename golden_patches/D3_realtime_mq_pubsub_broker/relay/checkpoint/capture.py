from errors import Disposition
from .store import SQL,known_group,find,encode
from .observe import observed
from .summary import summarize


def capture(db, request):
    known_group(db,request)
    saved = find(db,request)
    if saved is not None:
        if saved["now"] != request["now"]:
            raise Disposition("CONFLICT")
        return saved
    items = [observed(row,request["now"]) for row in db.execute(SQL["observe"], request)]
    ordinal = db.execute(SQL["next_ordinal"],request).fetchone()[0]
    summary = summarize(request,ordinal,items)
    db.execute(SQL["store_header"],{**request,"ordinal":ordinal,"summary":encode(summary)})
    db.executemany(SQL["store_item"],(
        {**request,"seq":r["seq"],"state":r["state"],"body":encode(r)} for r in items
    ))
    return summary
