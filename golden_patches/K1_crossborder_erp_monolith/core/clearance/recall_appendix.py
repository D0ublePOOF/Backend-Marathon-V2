"""Issue and reprint the claim attachment using the state at the instant of filing."""
import json
from ..errors import DomainError
from . import claim_refs


def collect(db, tenant, refs):
    pages = []
    for claim, edition in refs:
        key = (tenant, claim, edition)
        record = db.execute(
            "SELECT s.document,p.delivery,a.edition FROM recall_seal s "
            "LEFT JOIN recall_posting p USING(tenant,claim,edition) "
            "LEFT JOIN recall_acknowledgement a USING(tenant,claim,edition) "
            "WHERE s.tenant=? AND s.claim=? AND s.edition=?", key).fetchone()
        if record is None:
            raise DomainError("recall_missing", 404)
        doc = json.loads(record[0])
        pages.append({"claim":claim, "edition":edition, "high":doc["high"], "delta":doc["delta"],
                      "posted":record[1] is not None, "acknowledged":record[2] is not None})
    return pages


def file(db, tenant, packet, refs):
    pages = collect(db, tenant, refs)
    claim_refs.remember(db, tenant, packet, refs)
    db.execute("INSERT INTO clearance_claim_archive(tenant,packet,pages) VALUES(?,?,?)",
               (tenant, packet, json.dumps(pages,ensure_ascii=True,separators=(",",":"))))


def reprint(db, tenant, packet):
    row = db.execute("SELECT pages FROM clearance_claim_archive WHERE tenant=? AND packet=?",
                     (tenant, packet)).fetchone()
    if row is not None:
        return json.loads(row[0])
    if claim_refs.indexed(db, tenant, packet):
        raise DomainError("recall_archive_missing")
    return []
