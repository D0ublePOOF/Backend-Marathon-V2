"""References printed on the customs packet's claim appendix."""
import json
from ..errors import DomainError
from ..desk_register import label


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


def reprint(db, tenant, packet):
    return collect(db, tenant, indexed(db, tenant, packet))

def pool_index(db, tenant, packet):
    return [tuple(r) for r in db.execute(
        "SELECT fund,file,edition,as_of_day FROM clearance_pool_slip WHERE tenant=? AND packet=? "
        "ORDER BY fund,file,edition", (tenant, packet))]


def register_pool(db, tenant, packet, values):
    if not isinstance(values, list):
        raise DomainError("pool_invalid", 422)
    for value in values:
        if not isinstance(value, dict) or not {"fund","file","edition","through"} <= value.keys():
            raise DomainError("pool_invalid", 422)
        fund, file, edition = (label(value[k]) for k in ("fund", "file", "edition"))
        if type(value["through"]) is not int or not 1 <= value["through"] <= 1000000:
            raise DomainError("pool_invalid", 422)
        db.execute("INSERT OR REPLACE INTO clearance_pool_slip(tenant,packet,fund,file,edition,as_of_day) "
                   "VALUES(?,?,?,?,?,?)", (tenant,packet,fund,file,edition,value["through"]))


def current_pool_pages(db, tenant, packet):
    results = []
    for fund, file, edition, through in pool_index(db, tenant, packet):
        source = db.execute("SELECT receipt FROM pool_archive WHERE tenant=? AND fund=? AND file=? AND edition=?",
                            (tenant,fund,file,edition)).fetchone()
        if source is None:
            continue
        signed = json.loads(source[0])
        results.append({"fund":fund, "file":file, "edition":edition, "through":through,
                        "issued":signed["quote"]["high"], "known":signed["known"], "charge":signed["charge"]})
    return results
