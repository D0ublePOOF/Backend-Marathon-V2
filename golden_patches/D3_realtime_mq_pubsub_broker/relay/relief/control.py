from errors import Disposition
from . import forms,store


def pairs(rows):
    return {(row["shard"],row["member"]) for row in rows}


def listing(pairs):
    return [{"shard":shard,"member":member} for shard,member in sorted(pairs)]


def targets(receipt):
    return {(row["shard"],member) for row in receipt["placements"] for member in row["members"]}


def transition(plan,actions,now):
    owned = pairs(plan["current"]["owners"])
    target = targets(plan["receipt"])
    for action in actions:
        shard = action["shard"]
        pair = (shard,action["member"])
        if action["op"] == "release":
            if pair not in owned or pair in target:
                raise Disposition("FENCE")
            owned.remove(pair)
            continue
        if pair in owned or pair not in target:
            raise Disposition("FENCE")
        if any(key == shard and (key,member) not in target for key,member in owned):
            raise Disposition("FENCE")
        for lease in plan["cuts"][shard]["fences"]:
            if now < lease["until"] and (shard,lease["owner"]) not in target:
                raise Disposition("FENCE")
        owned.add(pair)
    return listing(owned)


def step(db,req):
    action = forms.step(req)
    plan = store.get_plan(db,req)
    replay = store.replay(db,req,action["ticket"])
    if replay is not None:
        identity,current = replay
        if identity != action:
            raise Disposition("CONFLICT")
        return current
    current = plan["current"]
    if current["sealed"]:
        raise Disposition("SEALED")
    if action["base"] != current["version"]:
        raise Disposition("STALE")
    if action["now"] < current["now"]:
        raise Disposition("CLOCK")
    owners = transition(plan,action["actions"],action["now"])
    state = {**current,"now":action["now"],"owners":owners,"version":action["base"]+1}
    entry = {"version":state["version"],"now":state["now"],"ticket":action["ticket"],
             "actions":action["actions"],"sealed":False}
    store.append(db,req,state,entry,action)
    return state


def seal(db,req):
    base = forms.integer(req.get("base"))
    plan = store.get_plan(db,req)
    current = plan["current"]
    if current["sealed"]:
        if plan["seal_base"] != base:
            raise Disposition("STALE")
        return current
    if base != current["version"]:
        raise Disposition("STALE")
    if pairs(current["owners"]) != targets(plan["receipt"]):
        raise Disposition("PENDING")
    state = {**current,"sealed":True,"version":base+1}
    entry = {"version":state["version"],"now":state["now"],"ticket":None,"actions":[],"sealed":True}
    store.append(db,req,state,entry,{"base":base},seal_base=base)
    return state
