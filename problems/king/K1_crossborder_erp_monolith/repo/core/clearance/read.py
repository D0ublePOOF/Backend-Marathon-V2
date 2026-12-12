import json
from ..errors import DomainError


def read(db, tenant, packet):
    item = db.execute("SELECT * FROM clearance_packets WHERE tenant=? AND packet=?", (tenant, packet)).fetchone()
    if item is None:
        raise DomainError("unknown_packet", 404)
    return {"packet": packet, "revision": item["book_revision"], "digest": item["digest"],
            "state": item["state"], "sealed_revision": item["sealed_revision"],
            **json.loads(item["payload"])}


def events(db, tenant, packet):
    read(db, tenant, packet)
    return {"packet": packet, "events": [dict(row) for row in db.execute(
        "SELECT phase, station, revision FROM clearance_events WHERE tenant=? AND packet=? ORDER BY revision,phase",
        (tenant, packet))]}
