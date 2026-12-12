import json
from errors import Disposition
from checkpoint.store import header
from . import store


def acquire(db,request):
    source = request["source"]
    if "tape" in source:
        tape = store.document(db,request,"tape",source["tape"])
        return tape["now"],tape["rows"]
    mark = source["mark"]
    frozen = header(db,{**request,"mark":mark})
    items = db.execute(
        "SELECT body FROM consumer_mark_item WHERE lane=? AND subscriber=? AND mark=? ORDER BY seq",
        (*store.cabinet(request),mark)
    )
    return frozen["now"],[json.loads(row["body"]) for row in items]


def continuity(parent,now,history):
    if now < parent["current"]["now"]:
        raise Disposition("HISTORY")
    old = {row["seq"]:row for row in parent["history"]}
    current = {row["seq"]:row for row in history}
    tail = max(old,default=0)
    for seq, prev in old.items():
        item = current.get(seq)
        if item is None or item["key"] != prev["key"] or item["generation"] < prev["generation"]:
            raise Disposition("HISTORY")
        if item["generation"] == prev["generation"]:
            if item["attempt"] < prev["attempt"]:
                raise Disposition("HISTORY")
            if prev["state"] == "acked" and item["state"] != "acked":
                raise Disposition("HISTORY")
    if any(seq <= tail and seq not in old for seq in current):
        raise Disposition("HISTORY")


def partition(shards,history):
    by_key = {row["key"]:row for row in history}
    covered = set()
    details = {}
    for shard in shards:
        rows = []
        for key in shard["keys"]:
            if key in covered or key not in by_key:
                raise Disposition("COVERAGE")
            covered.add(key)
            rows.append(by_key[key])
        rows.sort(key=lambda row:row["seq"])
        floor,work = 0,0
        fences = []
        for row in rows:
            if row["state"] != "acked":
                work += 1
                if row["state"] == "leased":
                    fences.append({"owner":row["owner"],"until":row["until"]})
            elif not work:
                floor = row["seq"]
        details[shard["id"]] = {**shard,"work":work,"floor":floor,"fences":fences}
    outstanding = {row["key"] for row in history if row["state"]!="acked"}
    if not outstanding.issubset(covered):
        raise Disposition("COVERAGE")
    return details
