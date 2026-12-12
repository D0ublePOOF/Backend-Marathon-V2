import json
from . import changes, checkpoints, documents, flag_reviews, plans, profiles, resolver
from .deferred.actions import HANDLERS as schedule_actions, MUTATIONS as schedule_mutations
from .errors import DomainError
from .reporting import report
from .sample.actions import HANDLERS as sample_actions, MUTATIONS as sample_mutations
from .impact.actions import HANDLERS as impact_actions, MUTATIONS as impact_mutations

from .watch.desk import handle as watch

def dispatch(db, engine, action, b):
    if action == "health":
        return {"ready": True}
    tenant = b["tenant"]
    mutations = {"watchNotice","watchSeal","watchTransfer","flagFreeze","publish","rollout","rollback","checkpoint","reconcile"} | sample_mutations | impact_mutations | schedule_mutations
    db.execute("BEGIN IMMEDIATE" if action in mutations or action == "open" else "BEGIN")
    if action == "open":
        if db.execute("SELECT 1 FROM tenants WHERE tenant=?", (tenant,)).fetchone():
            raise DomainError("already_open")
        profile = b.get("profile", "standard")
        baseline = profiles.defaults(profile, b.get("defaults", {}))
        db.execute("INSERT INTO tenants VALUES(?,?,?,0)", (tenant,profile,json.dumps(baseline)))
        documents.store(db, tenant, {}, "bootstrap")
        reply = plans.append(db, tenant, "open", dict(generation=0,stable=0,candidate=None,weight=0,salt="bootstrap"))
    else:
        head = plans.head(db, tenant)
        if action in {"watchNotice","watchSeal","watchPreview","watchTransfer","watchPrint","watchRelief","watchPassage"}:
            reply = watch(db, engine, tenant, head, action, b)
        elif action in {"flagReview", "flagCompare", "flagFreeze", "flagReceipt"}:
            reply = flag_reviews.handle(db, engine, tenant, head, action, b)
        elif action in schedule_actions:
            reply = schedule_actions[action](db, engine, tenant, head, b)
        elif action in impact_actions:
            reply = impact_actions[action](db, engine, tenant, head, b)
        elif action in sample_actions:
            reply = sample_actions[action](db, engine, tenant, head, b)
        elif action == "checkpoint":
            reply = checkpoints.checkpoint(db, engine, tenant, head, b)
        elif action == "reconcile":
            reply = checkpoints.reconcile(db, tenant, head, b)
        elif action in mutations:
            reply = changes.submit(db,tenant,action,head,b)
        elif action == "resolve":
            reply = resolver.resolve(db,engine,tenant,head,b)
        elif action == "epoch":
            reply = {"generation": head["generation"]}
        elif action == "plan":
            reply = head
        elif action == "history":
            reply = plans.at(db, tenant, b["target"])
        elif action == "report":
            reply = report(db,b)
        else:
            raise DomainError("unknown_operation", 404)
    db.commit()
    return reply
