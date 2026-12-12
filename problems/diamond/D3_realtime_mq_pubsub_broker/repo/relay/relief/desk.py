import json
from errors import Disposition
from . import forms, store

def file(db,req,kind,key,payload):
    db.execute("INSERT OR REPLACE INTO duty_pilot VALUES(?,?,?,?,?)",
               (req["lane"],req["group"],kind,req[key],json.dumps(payload)))
    return payload

def lookup(db,req,kind,key):
    value=db.execute("SELECT payload FROM duty_pilot WHERE lane=? AND subscriber=? AND kind=? AND name=?",
                     (req["lane"],req["group"],kind,req[key])).fetchone()
    if value is None:
        raise Disposition("MISSING")
    return json.loads(value[0])

def first_available(db, req):
    roster = store.document(db,req,"roster",req["roster"])
    members = roster["members"]
    available = {member["id"]:member["slots"] for member in members}
    placements = []
    for shard in req["shards"]:
        choices=[]
        for member in members:
            key=member["id"]
            if available[key] and shard["tag"] in member["tags"]:
                choices.append(key)
                available[key]-=1
                if len(choices)==shard["copies"]:
                    break
        placements.append({"shard":shard["id"],"members":choices,
                           "missing":shard["copies"]-len(choices),"work":len(shard["keys"]),"floor":0})
    return {"lane":req["lane"],"group":req["group"],"plan":req["plan"],"parent":req.get("parent"),
            "now":0,"placements":placements,"filled":sum(len(x["members"]) for x in placements),
            "retained":0}


def dispatch(db,req):
    op=req["op"]
    if op in ("boardDrill","boardCandidates"):
        from .drill import local_candidates
        return local_candidates(db,req)
    if op=="boardRoster":
        return store.register(db,"roster",forms.roster(req))
    if op=="boardTape":
        return store.register(db,"tape",forms.tape(req))
    if op=="boardPlan":
        return file(db,req,"plan","plan",first_available(db,req))
    if op=="boardRead":
        return lookup(db,req,"plan","plan")
    if op=="boardLog":
        return {"rows":[],"next":None}
    raise Disposition("MISSING")
