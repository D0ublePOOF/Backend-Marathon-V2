import json
from core import plans
from core.errors import DomainError
from . import history, records, report, store

FIELDS = ("sample", "checkpoint", "source", "witness", "environment", "application")


def validate_scope(body):
    for key in ("environment", "application"):
        if not isinstance(body[key], str) or not body[key] or len(body[key]) > 120:
            raise DomainError("invalid_impact_scope", 422)


def stamp(engine, request, settings, entries):
    ticket = ["impact-v1", request, [settings[field] for field in FIELDS], settings["destination"], entries]
    text = store.wire(ticket)
    token, = engine.call("seal", text.encode("utf-8").hex())
    return token


def compute(db, engine, tenant, settings):
    subjects, _ = history.context(db, tenant, settings["sample"], settings["checkpoint"], settings["witness"])
    source, target = history.at(db, tenant, settings["source"], settings["destination"])
    return report.compare(db, engine, tenant, source, target, subjects, settings["environment"], settings["application"])


def furnish(db, engine, tenant, _head, body):
    ticket = body["request"]
    if type(body["source"]) is not int or body["source"] < 0:
        raise DomainError("unknown_generation", 404)
    validate_scope(body)
    settings = {key: body[key] for key in FIELDS}
    prior = store.read(db, "review", tenant, ticket)
    if prior is not None:
        if any(prior[key] != settings[key] for key in FIELDS):
            raise DomainError("request_conflict")
        return records.view(db, tenant, ticket, prior)
    _, checkpoint = history.context(db, tenant, body["sample"], body["checkpoint"], body["witness"])
    settings["destination"] = checkpoint["target"]
    comparison = compute(db, engine, tenant, settings)
    token = stamp(engine, ticket, settings, comparison)
    store.query(db, "stage", tenant=tenant, request=ticket, stamp=token, **settings)
    store.project(db, tenant, ticket, comparison, 0)
    return records.view(db, tenant, ticket, history.review(db, tenant, ticket))


def validate_stamp(body, prior):
    if body["stamp"] != prior["stamp"]:
        raise DomainError("impact_stamp_mismatch")


def refresh(db, engine, tenant, _head, body):
    ticket = body["request"]
    prior = history.review(db, tenant, ticket)
    validate_stamp(body, prior)
    comparison = compute(db, engine, tenant, prior)
    if stamp(engine, ticket, prior, comparison) != prior["stamp"]:
        raise DomainError("inconsistent_impact", 503)
    current = store.read(db, "summary", tenant, ticket)
    if json.loads(current["report"]) != comparison:
        store.project(db, tenant, ticket, comparison, current["repairs"] + 1)
    return records.view(db, tenant, ticket, prior)


def apply(db, engine, tenant, head, body):
    ticket = body["request"]
    prior = history.review(db, tenant, ticket)
    validate_stamp(body, prior)
    executed = store.read(db, "execution", tenant, ticket)
    if executed is not None:
        return json.loads(executed["plan"])
    if type(body["expect"]) is not int or body["expect"] != head["generation"] or head["generation"] != prior["source"]:
        raise DomainError("stale_generation")
    summary = json.loads(store.read(db, "summary", tenant, ticket)["report"])
    if stamp(engine, ticket, prior, summary) != prior["stamp"]:
        raise DomainError("inconsistent_impact", 503)
    target = plans.at(db, tenant, prior["destination"])
    state = {**target, "generation": head["generation"] + 1}
    plans.append(db, tenant, "impactApply", state)
    store.query(db, "execute", tenant=tenant, request=ticket, generation=state["generation"], plan=store.wire(state))
    return state
