from errors import Disposition
from . import forms,store,inventory,control
from .placement import assigned


def create_plan(db,raw):
    req = forms.plan(raw)
    previous = store.get_plan(db,req,required=False)
    if previous is not None:
        if previous["identity"] != req:
            raise Disposition("CONFLICT")
        return previous["receipt"]
    roster = store.document(db,req,"roster",req["roster"])
    parent = None
    owners = set()
    if req["parent"] is not None:
        parent = store.get_plan(db,{**req,"plan":req["parent"]})
        if not parent["current"]["sealed"]:
            raise Disposition("PENDING")
        owners = control.pairs(parent["current"]["owners"])
    now,history = inventory.acquire(db,req)
    if parent is not None:
        inventory.continuity(parent,now,history)
    cuts = inventory.partition(req["shards"],history)
    placements,filled,retained = assigned(req,cuts,roster["members"],owners)
    receipt = {
        **forms.scope(req),"plan":req["plan"],"parent":req["parent"],"now":now,
        "placements":placements,"filled":filled,"retained":retained,
    }
    current = {**forms.scope(req),"plan":req["plan"],"version":0,"now":now,
               "owners":control.listing(owners),"sealed":False}
    store.create(db,req,receipt,history,cuts,current)
    return receipt


def dispatch(db,req):
    op = req["op"]
    forms.scope(req)
    if op in ("boardDrill","boardCandidates"):
        from . import drill
        return drill.exercise(db,req) if op == "boardDrill" else drill.shortlist(db,req)
    if op == "boardRoster":
        return store.register(db,"roster",forms.roster(req))
    if op == "boardTape":
        return store.register(db,"tape",forms.tape(req))
    if op == "boardPlan":
        return create_plan(db,req)
    if op not in ("boardRead","boardState","boardStep","boardSeal","boardLog"):
        raise Disposition("INVALID")
    forms.name(req.get("plan"))
    if op in ("boardRead","boardState"):
        plan = store.get_plan(db,req)
        return plan["receipt" if op == "boardRead" else "current"]
    if op == "boardStep":
        return control.step(db,req)
    if op == "boardSeal":
        return control.seal(db,req)
    return store.audit(db,req,forms.integer(req.get("after",0)),forms.integer(req.get("limit",25),1,50))
