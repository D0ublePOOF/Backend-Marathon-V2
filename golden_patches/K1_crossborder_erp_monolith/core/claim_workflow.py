"""File, quote, seal, and deliver recall claims from the three service counters."""

import json

from . import claim_dispatch_log, claim_exposure, claim_forms, claim_ledger
from .errors import DomainError


REQUEST_FIELDS = {
    "recall_reserve": (("tenant", "claim"), ("report", "version", "cut")),
    "recall_postings": (("tenant", "claim"), ("report",)),
    "recall-seal": (("tenant", "claim", "edition", "version", "cut"), ()),
    "recall-copy": (("tenant", "claim", "edition"), ()),
    "recall-apply": (("tenant", "claim", "edition", "delivery"), ()),
    "recall-ack": (("tenant", "claim", "edition", "delivery"), ()),
}


def cutoff(value):
    names = ("origin", "cost", "bank")
    claim_forms.fields(value, names)
    return {name: claim_forms.sequence(value[name]) for name in names}


def seal(db, engine, key, version, cut):
    tenant, claim, edition = key
    old = claim_dispatch_log.find_edition(db, key)
    if old is not None:
        document = json.loads(old["document"])
        if old["version"] != version or document["cut"] != cut:
            raise DomainError("recall_conflict")
        return document

    form = claim_forms.fetch(db, tenant, claim)
    if form["version"] != version or claim_exposure.current_cut(db, tenant, form) != cut:
        raise DomainError("recall_stale")

    estimate = claim_exposure.quote(db, engine, tenant, claim, form, cut)
    prior = db.execute("SELECT edition,serial,document FROM recall_seal WHERE tenant=? AND claim=? "
                       "ORDER BY serial DESC LIMIT 1", (tenant, claim)).fetchone()
    serial = 1 if prior is None else prior["serial"] + 1
    previous = None if prior is None else prior["edition"]
    previous_high = 0 if prior is None else int(json.loads(prior["document"])["high"])
    delta = str(int(estimate["high"]) - previous_high)
    document = {**estimate, "edition": edition, "serial": serial, "previous": previous, "delta": delta}
    db.execute("INSERT INTO recall_seal(tenant,claim,edition,serial,version,document) VALUES(?,?,?,?,?,?)",
               (*key, serial, version, claim_forms.pack(document)))
    return document


def handle(db, engine, action, body):
    if action == "recall-file":
        return claim_forms.file(db, body)
    if action not in REQUEST_FIELDS:
        raise DomainError("unknown_operation", 404)
    claim_forms.fields(body, *REQUEST_FIELDS[action])
    tenant, claim = (claim_forms.label(body[name]) for name in ("tenant", "claim"))
    if action == "recall_reserve":
        version = claim_forms.sequence(body["version"]) if "version" in body else None
        cut = cutoff(body["cut"]) if "cut" in body else None
        form = claim_forms.fetch(db, tenant, claim, version)
        return claim_exposure.quote(db, engine, tenant, claim, form, cut)
    if action == "recall_postings":
        return claim_dispatch_log.postings(db, tenant, claim)

    key = tenant, claim, claim_forms.label(body["edition"])
    if action == "recall-seal":
        return seal(db, engine, key, claim_forms.sequence(body["version"]), cutoff(body["cut"]))

    delivery = claim_forms.label(body["delivery"]) if action != "recall-copy" else None
    archived = claim_dispatch_log.find_edition(db, key)
    if archived is None:
        raise DomainError("recall_missing", 404)
    if action == "recall-copy":
        return json.loads(archived["document"])
    if action == "recall-apply":
        return claim_ledger.apply(db, key, archived, delivery)
    return claim_dispatch_log.ack(db, key, delivery)
