"""References printed on the customs packet's claim appendix."""
from ..errors import DomainError
from ..claim_forms import label


def references(value):
    if not isinstance(value, list) or len(value) > 24:
        raise DomainError("invalid_recall", 422)
    keys = []
    for row in value:
        if not isinstance(row, dict) or set(row) != {"claim", "edition"}:
            raise DomainError("invalid_recall", 422)
        keys.append((label(row["claim"]), label(row["edition"])))
    if len(set(keys)) != len(keys):
        raise DomainError("invalid_recall", 422)
    return sorted(keys)


def indexed(db, tenant, packet):
    return [tuple(r) for r in db.execute(
        "SELECT claim, edition FROM clearance_claim_pages WHERE tenant=? AND packet=? ORDER BY claim,edition",
        (tenant, packet))]


def remember(db, tenant, packet, refs):
    db.executemany("INSERT INTO clearance_claim_pages(tenant,packet,claim,edition) VALUES(?,?,?,?)",
                   [(tenant,packet,claim,edition) for claim,edition in refs])
