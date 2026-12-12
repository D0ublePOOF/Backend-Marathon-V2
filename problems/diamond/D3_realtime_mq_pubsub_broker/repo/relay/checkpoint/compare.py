from .store import find


def compare(db, request):
    first, last = (find(db,{**request,"mark":request[name]}) for name in ("before","after"))
    return {"before":request["before"],"after":request["after"],"rows":[],"count_change":
            (last or {}).get("last",0)-(first or {}).get("last",0)}
