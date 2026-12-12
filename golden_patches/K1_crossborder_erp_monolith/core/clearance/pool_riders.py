"""Customs attachments comparing a countersigned award with the fund book as filed."""
import json

from .. import fund_book
from ..errors import DomainError


def _identifier(value):
    if (not isinstance(value, str) or not 1 <= len(value) <= 80 or "\0" in value
            or any(0xd800 <= ord(char) <= 0xdfff for char in value)):
        raise DomainError("pool_invalid", 422)
    return value


def references(slips):
    if not isinstance(slips, list) or len(slips) > 24:
        raise DomainError("pool_invalid", 422)
    entries = {}
    for slip in slips:
        if not isinstance(slip, dict) or set(slip) != {"fund", "file", "edition", "through"}:
            raise DomainError("pool_invalid", 422)
        key = tuple(_identifier(slip[n]) for n in ("fund", "file", "edition"))
        through = slip["through"]
        if key in entries or type(through) is not int or not 1 <= through <= 1_000_000:
            raise DomainError("pool_invalid", 422)
        entries[key] = through
    return [(*key, entries[key]) for key in sorted(entries)]


def indexed(db, tenant, packet):
    return [tuple(r) for r in db.execute(
        "SELECT fund,file,edition,as_of_day FROM clearance_pool_slip WHERE tenant=? AND packet=? "
        "ORDER BY fund,file,edition", (tenant, packet))]


def staple(db, tenant, packet, refs):
    heads = {}
    statements = {}
    for fund, file, edition, through in refs:
        signed = db.execute("SELECT root_notice,receipt FROM pool_archive "
                            "WHERE tenant=? AND fund=? AND file=? AND edition=?",
                            (tenant, fund, file, edition)).fetchone()
        if signed is None:
            raise DomainError("pool_missing", 404)
        if fund not in heads:
            heads[fund] = fund_book.head(db, tenant, fund)
        known = heads[fund]
        period = (fund, through)
        if period not in statements:
            view = fund_book.statement(db, tenant, fund, through, known)
            statements[period] = {r["charge"]: r for r in view["charges"]}
        page = {"fund": fund, "file": file, "edition": edition, "through": through,
                "issued": json.loads(signed["receipt"])["quote"]["high"], "known": known,
                "charge": statements[period].get(signed["root_notice"])}
        key = (tenant, packet, fund, file, edition)
        db.execute("INSERT INTO clearance_pool_slip(tenant,packet,fund,file,edition,as_of_day) "
                   "VALUES(?,?,?,?,?,?)", (*key, through))
        db.execute("INSERT INTO clearance_pool_print(tenant,packet,fund,file,edition,page) "
                   "VALUES(?,?,?,?,?,?)", (*key, json.dumps(page, ensure_ascii=True, separators=(",", ":"))))


def pages(db, tenant, packet):
    rows = db.execute("SELECT p.page FROM clearance_pool_slip s LEFT JOIN clearance_pool_print p "
                      "USING(tenant,packet,fund,file,edition) WHERE s.tenant=? AND s.packet=? "
                      "ORDER BY s.fund,s.file,s.edition", (tenant, packet))
    result = []
    for row in rows:
        if row[0] is None:
            raise DomainError("pool_archive_missing")
        result.append(json.loads(row[0]))
    return result
