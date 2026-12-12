from .evidence_cursor import after, make
from .evidence_frames import certificate
from .evidence_rows import filing_rows
from . import evidence_store as store
from .read import read
from ..errors import DomainError


def file(db, engine, tenant, packet, revision):
    rows = list(filing_rows(db, tenant))
    digest = certificate(engine, tenant, packet, revision, rows)
    store.write(db, tenant, packet, digest, rows)


def view(db, engine, tenant, packet, *, cursor=None, limit=50):
    original = read(db, tenant, packet)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise DomainError("invalid_evidence_limit", 422)
    summary = store.head(db, tenant, packet)
    if summary is None:
        raise DomainError("unknown_evidence", 404)
    receipt, count = summary["receipt"], summary["count"]
    offset = after(cursor, tenant, packet, receipt, count)
    window = store.scan(db, tenant, packet, offset, limit + 1)
    page = window[:limit]
    next_page = make(tenant, packet, receipt, page[-1]["ordinal"]) if len(window) > limit else None
    return {"packet": packet, "revision": original["revision"], "evidence_digest": receipt,
            "count": count, "rows": page, "next": next_page}
