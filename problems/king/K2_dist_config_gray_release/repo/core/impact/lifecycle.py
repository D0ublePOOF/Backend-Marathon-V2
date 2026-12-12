from core import plans
from core.errors import DomainError
from . import history, records, report, store


def stamp(engine, witness, source, destination, entries):
    text = store.wire([witness, source, destination])
    token, = engine.call("seal", text.encode("utf-8").hex())
    return token


def furnish(db, engine, tenant, head, body):
    ticket = body["request"]
    prior = store.read(db,"review",tenant,ticket)
    if prior:
        return records.view(db,tenant,ticket,prior)
    subjects, transfer = history.context(db,tenant,body["sample"],body["checkpoint"],body["witness"])
    _, destination = history.at(db,tenant,head["generation"],transfer["target"])
    value = report.compare(db,engine,tenant,head,destination,subjects,body["environment"],body["application"])
    token = stamp(engine,body["witness"],head["generation"],destination["generation"],value)
    store.query(db,"stage",tenant=tenant,request=ticket,sample=body["sample"],checkpoint=body["checkpoint"],
           source=head["generation"],destination=destination["generation"],witness=body["witness"],
           environment=body["environment"],application=body["application"],stamp=token)
    store.project(db,tenant,ticket,value,0)
    return records.view(db,tenant,ticket,history.review(db,tenant,ticket))


def refresh(db,engine,tenant,head,body):
    ticket = body["request"]
    prior = history.review(db,tenant,ticket)
    subjects, _ = history.context(db,tenant,prior["sample"],prior["checkpoint"],prior["witness"])
    _, destination = history.at(db,tenant,head["generation"],prior["destination"])
    value = report.compare(db,engine,tenant,head,destination,subjects,prior["environment"],prior["application"])
    old = store.read(db,"summary",tenant,ticket)
    store.project(db,tenant,ticket,value,old["repairs"]+1)
    return records.view(db,tenant,ticket,prior)


def apply(db,engine,tenant,head,body):
    prior = history.review(db,tenant,body["request"])
    if body["expect"] != head["generation"]:
        raise DomainError("stale_generation")
    target = plans.at(db,tenant,prior["destination"])
    state = {**target,"generation":head["generation"]+1}
    plans.append(db,tenant,"impactApply",state)
    store.query(db,"execute",tenant=tenant,request=body["request"],generation=state["generation"],plan=store.wire(state))
    return state
