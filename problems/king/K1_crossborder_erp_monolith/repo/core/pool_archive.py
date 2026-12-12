"""Joint-claim cover sheets for the treasury counter."""
import json

from . import desk_register, fund_book, pool_quote
from .errors import DomainError


def print_sheet(db, tenant, fund, stored):
    receipt = json.loads(stored["receipt"])
    ledger = fund_book.statement(db, tenant, fund, receipt["day"])
    for row in ledger["charges"]:
        if row["charge"] == stored["posting"]:
            receipt["charge"] = row
            break
    receipt["known"] = ledger["known"]
    return receipt


def handle(db, engine, action, body):
    if action not in {"pool-copy", "pool-close"}:
        raise DomainError("unknown_operation", 404)
    required = ["tenant", "fund", "file", "edition"]
    if action == "pool-close":
        required += ["previous", "posting", "base", "day", "members", "cut"]
    try:
        desk_register.fields(body, required)
        tenant, fund, file, edition = [desk_register.label(body[k]) for k in required[:4]]
        if action == "pool-close":
            posting = desk_register.label(body["posting"])
            base = desk_register.sequence(body["base"])
            day = desk_register.sequence(body["day"], 1, 1000000)
    except DomainError as error:
        raise DomainError("pool_invalid", 422) from error
    key = (tenant, fund, file, edition)
    stored = db.execute("SELECT * FROM pool_archive WHERE tenant=? AND fund=? AND file=? AND edition=?", key).fetchone()
    if action == "pool-copy":
        if stored is None:
            raise DomainError("pool_missing", 404)
        return print_sheet(db, tenant, fund, stored)

    pool_quote.validate(body["members"], body["cut"])
    if base != fund_book.head(db, tenant, fund):
        raise DomainError("pool_stale")
    if stored is not None:
        if posting != stored["posting"]:
            raise DomainError("pool_conflict")
        return print_sheet(db, tenant, fund, stored)
    latest = db.execute("SELECT edition,ordinal FROM pool_archive WHERE tenant=? AND fund=? AND file=? "
                        "ORDER BY ordinal DESC LIMIT 1", key[:3]).fetchone()
    previous = latest["edition"] if latest else None
    if body["previous"] != previous:
        raise DomainError("pool_stale")
    quoted = pool_quote.quote(db, engine, tenant, body["members"], body["cut"])
    occupied = db.execute("SELECT 1 FROM fund_paper WHERE tenant=? AND fund=? AND notice=?",
                          (tenant, fund, posting)).fetchone()
    if occupied is not None:
        raise DomainError("pool_posting")

    notice = fund_book.file_note(db, tenant, fund, posting, base, day,
                                 {"kind":"charge", "amount":quoted["high"]}, internal=True)
    live = fund_book.statement(db, tenant, fund, day)
    charge = next((row for row in live["charges"] if row["charge"] == posting), None)
    if charge is None:
        raise DomainError("fund_history")
    receipt = {"fund":fund, "file":file, "edition":edition, "previous":previous, "posting":posting,
               "day":day, "known":notice["known"], "quote":quoted, "charge":charge}
    request = {k:v for k,v in body.items() if k not in ("base","tenant")}
    position = latest["ordinal"] + 1 if latest else 1
    db.execute("INSERT INTO pool_archive(tenant,fund,file,edition,ordinal,posting,root_notice,request,receipt) "
               "VALUES(?,?,?,?,?,?,?,?,?)", (*key, position, posting, posting,
                                              desk_register.pack(request), desk_register.pack(receipt)))
    return receipt
