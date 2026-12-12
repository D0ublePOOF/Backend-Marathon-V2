"""Accept and reprint signed editions of a joint claim file on the counter transaction."""
import json

from . import claim_forms, fund_book, pool_funding, pool_quote
from .errors import DomainError


KEY = ("tenant", "fund", "file", "edition")
SIGNED_FIELDS = ("fund", "file", "edition", "previous", "posting", "day", "members", "cut")


def validate(body, closing):
    try:
        required = (*KEY, "previous", "posting", "base", "day", "members", "cut") if closing else KEY
        claim_forms.fields(body, required)
        for name in KEY:
            claim_forms.label(body[name])
        if closing:
            claim_forms.label(body["posting"])
            if body["previous"] is not None:
                claim_forms.label(body["previous"])
            claim_forms.sequence(body["base"])
            claim_forms.sequence(body["day"], 1, 1_000_000)
    except DomainError as error:
        raise DomainError("pool_invalid", 422) from error
    if closing:
        pool_quote.validate(body["members"], body["cut"])


def handle(db, engine, action, body):
    if action not in ("pool-close", "pool-copy"):
        raise DomainError("unknown_operation", 404)
    closing = action == "pool-close"
    validate(body, closing)
    key = tuple(body[name] for name in KEY)
    tenant, fund, file, edition = key
    old = db.execute("SELECT request,receipt FROM pool_archive WHERE tenant=? AND fund=? AND file=? AND edition=?",
                     key).fetchone()
    if not closing:
        if old is None:
            raise DomainError("pool_missing", 404)
        return json.loads(old["receipt"])

    request = {name: body[name] for name in SIGNED_FIELDS}
    if old is not None:
        if json.loads(old["request"]) != request:
            raise DomainError("pool_conflict")
        return json.loads(old["receipt"])

    prior = db.execute("SELECT edition,ordinal,posting,root_notice FROM pool_archive "
                       "WHERE tenant=? AND fund=? AND file=? ORDER BY ordinal DESC LIMIT 1",
                       (tenant, fund, file)).fetchone()
    previous = prior["edition"] if prior is not None else None
    if request["previous"] != previous or body["base"] != fund_book.head(db, tenant, fund):
        raise DomainError("pool_stale")

    members, cut = request["members"], request["cut"]
    pool_quote.assert_current(db, tenant, members, cut)
    posting, day = request["posting"], request["day"]
    pool_funding.require_unused(db, tenant, fund, posting)
    quote = pool_quote.quote(db, engine, tenant, members, cut)
    root, known, charge = pool_funding.book(db, tenant, fund, posting, body["base"], day, quote["high"], prior)
    receipt = {"fund": fund, "file": file, "edition": edition, "previous": previous,
               "posting": posting, "known": known, "day": day, "quote": quote, "charge": charge}

    ordinal = prior["ordinal"] + 1 if prior is not None else 1
    db.execute("INSERT INTO pool_archive(tenant,fund,file,edition,ordinal,posting,root_notice,request,receipt) "
               "VALUES(?,?,?,?,?,?,?,?,?)", (*key, ordinal, posting, root,
                                             claim_forms.pack(request), claim_forms.pack(receipt)))
    return receipt
