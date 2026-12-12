"""Read-only contingencies on the signed-off source plan."""
from errors import Disposition
from . import control,forms,store
from .placement import assigned


def locked(values):
    pins = set()
    for row in forms.rows(values):
        pair = forms.name(row.get("shard")),forms.name(row.get("member"))
        if pair in pins:
            raise Disposition("INVALID")
        pins.add(pair)
    return pins


def inputs(db,req):
    forms.name(req.get("plan"))
    anchor = store.get_plan(db,req)
    contract = anchor["identity"]
    roster = store.document(db,req,"roster",contract["roster"])
    owners = set()
    if contract["parent"] is not None:
        parent = store.get_plan(db,{**req,"plan":contract["parent"]})
        owners = control.pairs(parent["current"]["owners"])
    return anchor,roster["members"],owners


def changes(before,after):
    old = {row["shard"]: set(row["members"]) for row in before}
    rows = []
    for row in after:
        shard = row["shard"]
        new = set(row["members"])
        if old[shard] != new:
            rows.append({"shard":shard,"lost":sorted(old[shard]-new),
                         "gained":sorted(new-old[shard])})
    return rows


def exercise(db,req):
    anchor,members,owners = inputs(db,req)
    absent = set(forms.names(req.get("absent",[])))
    pins = locked(req.get("locks",[]))
    if not absent.issubset({member["id"] for member in members}):
        raise Disposition("MISSING")
    staff = [member for member in members if member["id"] not in absent]
    placements,filled,retained = assigned(req,anchor["cuts"],staff,owners,pins)
    initial = anchor["receipt"]
    return {
        **forms.scope(req),"plan":req["plan"],"placements":placements,
        "filled":filled,"retained":retained,
        "uncovered":initial["filled"]-filled,
        "changes":changes(initial["placements"],placements),
    }


def shortlist(db,req):
    anchor,members,owners = inputs(db,req)
    shard = forms.name(req.get("shard"))
    if shard not in anchor["cuts"]:
        raise Disposition("MISSING")
    result = []
    original = anchor["receipt"]
    for member in members:
        key = member["id"]
        try:
            _,filled,retained = assigned(req,anchor["cuts"],members,owners,{(shard,key)})
        except Disposition as error:
            if str(error) != "IMPOSSIBLE":
                raise
            continue
        result.append({"member":key,"uncovered":original["filled"]-filled,
                       "retained":retained})
    return {**forms.scope(req),"plan":req["plan"],"shard":shard,"candidates":result}
