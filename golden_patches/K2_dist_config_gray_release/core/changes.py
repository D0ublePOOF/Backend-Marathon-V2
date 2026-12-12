import json
from . import plans, traffic
from .errors import DomainError
from .restore import rewind

def submit(db, tenant, action, head, b):
    signature = json.dumps([action, {k:v for k,v in b.items() if k not in {"tenant","expect","request"}}],
                           sort_keys=True, separators=(",",":"), ensure_ascii=False)
    receipt = db.execute("SELECT signature,result FROM changes WHERE tenant=? AND request=?",
                         (tenant, b["request"])).fetchone()
    if receipt and receipt["signature"] != signature:
        raise DomainError("request_conflict")
    if receipt:
        return json.loads(receipt["result"])
    if b["expect"] != head["generation"]:
        raise DomainError("stale_generation")
    if action == "publish":
        state = traffic.publish(db, tenant, head, b)
    elif action == "rollout":
        state = traffic.rollout(head, b)
    else:
        state = rewind(db, tenant, head, b["target"])
    plans.append(db, tenant, action, state)
    db.execute("INSERT INTO changes VALUES(?,?,?,?,?,?)",
               (tenant,b["request"],action,signature,json.dumps(state),state["generation"]))
    return state
