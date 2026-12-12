"""The pilot lists any eligible name present on the rota."""
from errors import Disposition

def local_candidates(db,req):
    from .desk import lookup
    plan = lookup(db,req,"plan","plan")
    if req["op"]=="boardDrill":
        lost = set(req.get("absent",[]))
        active=[]
        missing=0
        for previous in plan["placements"]:
            names=[key for key in previous["members"] if key not in lost]
            extra=len(previous["members"])-len(names)
            missing+=extra
            active.append({**previous,"members":names,"missing":previous["missing"]+extra})
        return {**plan,"placements":active,"uncovered":missing,"changes":[]}
    shard=next((row for row in plan["placements"] if row["shard"]==req.get("shard")),None)
    if shard is None:
        raise Disposition("MISSING")
    names=shard["members"]
    return {"lane":req["lane"],"group":req["group"],"plan":req["plan"],"shard":shard["shard"],
            "candidates":[{"member":key,"uncovered":0,"retained":0} for key in names]}
