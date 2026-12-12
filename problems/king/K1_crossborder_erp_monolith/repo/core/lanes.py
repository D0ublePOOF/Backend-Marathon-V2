import json
from .database import ROOT
from .errors import DomainError

LANES = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "catalog/lanes").glob("*.json")}

def ranked(lane, stocks):
    if lane not in LANES:
        raise DomainError("unknown_lane", 422)
    priority = LANES[lane]["priority"]
    return sorted(stocks, key=lambda depot: (priority.index(depot) if depot in priority else len(priority), depot))
