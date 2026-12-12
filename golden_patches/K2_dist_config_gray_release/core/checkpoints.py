import json

from . import plans
from .errors import DomainError


def seal(engine, tenant, state):
    material = json.dumps(
        [tenant, state["generation"], state["stable"], state["candidate"], state["weight"], state["salt"]],
        ensure_ascii=False, separators=(",", ":"),
    )
    witness, = engine.call("seal", material.encode("utf-8").hex())
    return witness


def checkpoint(db, engine, tenant, _head, body):
    target = body["target"]
    if type(target) is not int or target < 0:
        raise DomainError("unknown_generation", 404)
    request = body["request"]
    existing = db.execute(
        "SELECT target,witness FROM checkpoints WHERE tenant=? AND request=?",
        (tenant, request),
    ).fetchone()
    if existing:
        if existing["target"] != target:
            raise DomainError("checkpoint_conflict")
        return dict(existing)
    state = plans.at(db, tenant, target)
    witness = seal(engine, tenant, state)
    db.execute("INSERT INTO checkpoints VALUES(?,?,?,?)", (tenant, request, target, witness))
    return {"target": target, "witness": witness}


def reconcile(db, tenant, head, body):
    request = body["request"]
    checkpoint_row = db.execute(
        "SELECT target,witness FROM checkpoints WHERE tenant=? AND request=?", (tenant, request),
    ).fetchone()
    if checkpoint_row is None:
        raise DomainError("unknown_checkpoint", 404)
    if body["witness"] != checkpoint_row["witness"]:
        raise DomainError("checkpoint_conflict")
    previous = db.execute(
        "SELECT result FROM handovers WHERE tenant=? AND request=?", (tenant, request),
    ).fetchone()
    if previous:
        return json.loads(previous["result"])
    if type(body["expect"]) is not int or body["expect"] != head["generation"]:
        raise DomainError("stale_generation")
    result = {**plans.at(db, tenant, checkpoint_row["target"]), "generation": head["generation"] + 1}
    plans.append(db, tenant, "reconcile", result)
    db.execute(
        "INSERT INTO handovers VALUES(?,?,?,?)", (tenant, request, result["generation"], json.dumps(result)),
    )
    return result
