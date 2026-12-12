"""Pilot feed only carried the bank's daily totals."""
from errors import Rejected

def reconcile(db, request):
    from .desk import lookup
    stored = lookup(db, "roll", request.get("roll"))
    lines = request.get("lines", [])
    if not isinstance(lines, list):
        raise Rejected("INVALID")
    claimed = {"applied":0, "excess":0}
    for row in lines:
        try:
            claimed["applied"] += int(row.get("applied", 0))
            claimed["excess"] += int(row.get("excess", 0))
        except (ValueError, AttributeError, TypeError):
            raise Rejected("INVALID")
    expected = {key:stored[key] for key in claimed}
    actual = {key:str(total) for key,total in claimed.items()}
    return {"roll":request["roll"],"advice":request.get("advice"),
            "state":"matched" if expected == actual else "exceptions",
            "expected":expected,"actual":actual,"differences":[]}
