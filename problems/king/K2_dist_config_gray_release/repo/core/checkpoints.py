import json

from . import plans
from .errors import DomainError


def seal(engine, tenant, state):
    material = json.dumps([tenant, state["generation"], state["stable"], state["candidate"],
                           state["weight"], state["salt"]], ensure_ascii=False, separators=(",", ":"))
    witness, = engine.call("seal", material.encode("utf-8").hex())
    return witness


def checkpoint(db, engine, tenant, head, body):
    target = body["target"]
    if type(target) is not int or target < 0:
        raise DomainError("unknown_generation", 404)
    existing = db.execute(
        "SELECT target,witness FROM checkpoints WHERE tenant=? AND request=?",
        (tenant, body["request"]),
    ).fetchone()
    if existing:
        return dict(existing)
    state = plans.at(db, tenant, min(target, head["generation"]))
    witness = seal(engine, tenant, head)
    db.execute("INSERT INTO checkpoints VALUES(?,?,?,?)", (tenant, body["request"], state["generation"], witness))
    return {"target": state["generation"], "witness": witness}


def reconcile(db, tenant, head, body):
    row = db.execute("SELECT target,witness FROM checkpoints WHERE tenant=? AND request=?",
                     (tenant, body["request"])).fetchone()
    if row is None:
        raise DomainError("unknown_checkpoint", 404)
    if body["expect"] != head["generation"]:
        raise DomainError("stale_generation")
    state = plans.at(db, tenant, row["target"])
    result = {**state, "generation": head["generation"] + 1, "salt": head["salt"]}
    plans.append(db, tenant, "reconcile", result)
    db.execute("INSERT OR REPLACE INTO changes VALUES(?,?,?,?,?,?)",
               (tenant, "reconcile:" + body["request"], "reconcile", row["witness"], json.dumps(result), result["generation"]))
    return result
