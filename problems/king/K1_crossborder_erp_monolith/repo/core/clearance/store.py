import json
from ..errors import DomainError
from .read import read


def maybe_read(db, tenant, packet):
    try:
        return read(db, tenant, packet)
    except DomainError as exc:
        if exc.code == "unknown_packet":
            return None
        raise


def event(db, tenant, packet, phase, station, revision):
    db.execute("INSERT INTO clearance_events VALUES(?,?,?,?,?)", (tenant, packet, phase, station, revision))


def begin(db, tenant, packet, revision, digest, contents, station):
    payload = json.dumps(contents, ensure_ascii=False, separators=(",", ":"))
    db.execute("INSERT INTO clearance_packets VALUES(?,?,?,?,?,'review',NULL)",
               (tenant, packet, revision, digest, payload))
    event(db, tenant, packet, "draft", station, revision)
    return read(db, tenant, packet)


def seal(db, tenant, packet, base_revision, station):
    updated = db.execute("UPDATE clearance_packets SET state='sealed', sealed_revision=? "
                         "WHERE tenant=? AND packet=? AND state='review' AND book_revision=?",
                         (base_revision, tenant, packet, base_revision))
    if updated.rowcount != 1:
        raise DomainError("stale_packet")
    db.execute("DELETE FROM clearance_claim_pages WHERE tenant=? AND packet=?", (tenant, packet))
    event(db, tenant, packet, "seal", station, base_revision)
    return read(db, tenant, packet)
