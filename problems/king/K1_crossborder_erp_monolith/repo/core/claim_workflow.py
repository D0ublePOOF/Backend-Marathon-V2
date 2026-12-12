"""The control sheet shared by the intake counter and the cashier."""
import json

from . import claim_dispatch_log as courier
from . import claim_exposure, desk_register
from .errors import DomainError


def estimate(db, engine, tenant, claim, body):
    version = desk_register.sequence(body["version"]) if "version" in body else None
    form = desk_register.fetch(db, tenant, claim, version)
    cut = None
    if "cut" in body:
        desk_register.fields(body["cut"], ("origin", "cost", "bank"))
        cut = {name: desk_register.sequence(body["cut"][name]) for name in ("origin", "cost", "bank")}
    return claim_exposure.quote(db, engine, tenant, claim, form, cut)


def circular(db, engine, tenant, claim, edition, body):
    desk_register.fields(body, ("version", "cut"))
    form = desk_register.fetch(db, tenant, claim)
    version = desk_register.sequence(body["version"])
    desk_register.fields(body["cut"], ("origin", "cost", "bank"))
    current = claim_exposure.current_cut(db, tenant, form)
    if form["version"] != version or body["cut"]["origin"] != current["origin"]:
        raise DomainError("recall_stale")
    key = (tenant, claim, edition)
    old = courier.find_edition(db, key)
    if old:
        paper = json.loads(old["document"])
        if paper["cut"] != body["cut"]:
            raise DomainError("recall_conflict")
        return reprint(db, engine, tenant, claim, old)
    report = estimate(db, engine, tenant, claim, body)
    prior = db.execute("SELECT edition,serial,document FROM recall_seal WHERE tenant=? AND claim=? "
                       "ORDER BY serial DESC LIMIT 1", (tenant, claim)).fetchone()
    last = json.loads(prior["document"]) if prior else None
    cover = {"claim":claim, "edition":edition, "serial":1 if prior is None else prior["serial"] + 1,
             "previous":prior["edition"] if prior else None, "version":version, "cut":report["cut"],
             "delta":str(int(report["high"]) - (int(last["high"]) if last else 0)), "high":report["high"]}
    db.execute("INSERT INTO recall_seal(tenant,claim,edition,serial,version,document) VALUES(?,?,?,?,?,?)",
               (*key, cover["serial"], version, desk_register.pack(cover)))
    return {**report, **cover}


def reprint(db, engine, tenant, claim, row):
    cover = json.loads(row["document"])
    sheet = estimate(db, engine, tenant, claim, {})
    for key in ("edition", "serial", "previous", "delta"):
        sheet[key] = cover[key]
    return sheet


def handle(db, engine, action, body):
    if action == "recall-file":
        return desk_register.file(db, body)
    desk_register.fields(body, ("tenant", "claim"))
    tenant, claim = (desk_register.label(body[key]) for key in ("tenant", "claim"))
    if action == "recall_reserve":
        return estimate(db, engine, tenant, claim, body)
    if action == "recall_postings":
        return courier.postings(db, tenant, claim)
    desk_register.fields(body, ("edition",))
    edition = desk_register.label(body["edition"])
    if action == "recall-seal":
        return circular(db, engine, tenant, claim, edition, body)
    archived = courier.find_edition(db, (tenant, claim, edition))
    if archived is None:
        raise DomainError("recall_missing", 404)
    if action == "recall-copy":
        return reprint(db, engine, tenant, claim, archived)
    if action in ("recall-ack", "recall-apply"):
        desk_register.fields(body, ("delivery",))
        return courier.receive(db, (tenant, claim, edition), archived, action, desk_register.label(body["delivery"]))
    raise DomainError("unknown_operation", 404)
