from errors import Disposition

INT_MAX = 2**53 - 1
STATES = {"ready","leased","delayed","dead","acked"}


def invalid():
    raise Disposition("INVALID")


def name(value):
    if not isinstance(value,str) or not 1 <= len(value) <= 80:
        invalid()
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        invalid()
    return value


def integer(value, low=0, high=INT_MAX):
    if type(value) is not int or not low <= value <= high:
        invalid()
    return value


def rows(value):
    if not isinstance(value,list) or any(not isinstance(row,dict) for row in value):
        invalid()
    return value


def names(value):
    if not isinstance(value,list):
        invalid()
    values = sorted(name(item) for item in value)
    if len(values) != len(set(values)):
        invalid()
    return values


def unique(values):
    if len(values) != len(set(values)):
        invalid()


def scope(req):
    return {"lane":name(req.get("lane")),"group":name(req.get("group"))}


def roster(req):
    members = []
    for row in rows(req.get("members")):
        members.append({"id":name(row.get("id")),"rack":name(row.get("rack")),
                        "slots":integer(row.get("slots"),0,16),"tags":names(row.get("tags"))})
    unique([member["id"] for member in members])
    return {**scope(req),"roster":name(req.get("roster")),
            "members":sorted(members,key=lambda member:member["id"])}


def tape_item(row, now):
    state = row.get("state")
    if not isinstance(state,str) or state not in STATES:
        invalid()
    owner, until, due = row.get("owner"), row.get("until"), row.get("due")
    if state == "leased":
        owner = name(owner)
        until = integer(until)
        if until <= now:
            invalid()
    elif owner is not None or until is not None:
        invalid()
    if due is not None:
        due = integer(due)
    if state == "delayed" and (due is None or due <= now):
        invalid()
    return {"seq":integer(row.get("seq"),1),"key":name(row.get("key")),"state":state,
            "attempt":integer(row.get("attempt")),"generation":integer(row.get("generation")),
            "owner":owner,"until":until,"due":due}


def tape(req):
    now = integer(req.get("now"))
    items = [tape_item(row,now) for row in rows(req.get("rows"))]
    unique([r["seq"] for r in items])
    unique([r["key"] for r in items])
    return {**scope(req),"tape":name(req.get("tape")),"now":now,
            "rows":sorted(items,key=lambda r:r["seq"])}


def plan(req):
    part = req.get("source")
    if not isinstance(part,dict) or set(part) not in ({"mark"},{"tape"}):
        invalid()
    kind = next(iter(part))
    shards = []
    for row in rows(req.get("shards")):
        data = row.get("keys")
        if not isinstance(data,list):
            invalid()
        shards.append({
            "id":name(row.get("id")), "tag":name(row.get("tag")),
            "copies":integer(row.get("copies"),1,2), "keys":sorted(name(key) for key in data),
        })
    unique([shard["id"] for shard in shards])
    parent = req.get("parent")
    return {**scope(req),"plan":name(req.get("plan")),"roster":name(req.get("roster")),
            "source":{kind:name(part[kind])},"parent":None if parent is None else name(parent),
            "shards":sorted(shards,key=lambda shard:shard["id"])}


def step(req):
    actions = []
    for row in rows(req.get("actions")):
        op = row.get("op")
        if op not in ("release","take"):
            invalid()
        actions.append({"op":op,"shard":name(row.get("shard")),"member":name(row.get("member"))})
    if not actions:
        invalid()
    unique([(item["shard"],item["member"]) for item in actions])
    actions.sort(key=lambda row:(row["op"]!="release",row["shard"],row["member"]))
    return {"ticket":name(req.get("ticket")),"now":integer(req.get("now")),
            "base":integer(req.get("base")),"actions":actions}
