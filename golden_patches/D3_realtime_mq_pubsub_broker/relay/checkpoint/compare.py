import json
from errors import Disposition
from .store import SQL,header


def compare(db,request):
    snapshots = []
    clocks = []
    for name in ("before","after"):
        key = {**request,"mark":request[name]}
        clocks.append(header(db,key)["now"])
        snapshots.append({r["seq"]:json.loads(r["body"]) for r in db.execute(SQL["compared"],key)})
    if clocks[0] > clocks[1]:
        raise Disposition("INVALID")
    left,right = snapshots
    rows = []
    for seq in sorted(left.keys()|right.keys()):
        before,after = left.get(seq),right.get(seq)
        if before != after:
            rows.append({"seq":seq,"before":before,"after":after})
    return {"before":request["before"],"after":request["after"],"rows":rows}
