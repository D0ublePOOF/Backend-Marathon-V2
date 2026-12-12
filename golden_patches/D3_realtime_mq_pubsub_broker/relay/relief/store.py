import json
from errors import Disposition


def packed(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True)


def cabinet(req):
    return req["lane"], req["group"]


def plan_id(req):
    return *cabinet(req), req["plan"]


def document(db,scope,kind,name):
    row = db.execute(
        "SELECT payload FROM duty_pilot WHERE lane=? AND subscriber=? AND kind=? AND name=?",
        (*cabinet(scope),kind,name)
    ).fetchone()
    if row is None:
        raise Disposition("MISSING")
    return json.loads(row["payload"])


def register(db,kind,packet):
    ident = (*cabinet(packet),kind,packet[kind])
    row = db.execute(
        "SELECT payload FROM duty_pilot WHERE lane=? AND subscriber=? AND kind=? AND name=?",ident
    ).fetchone()
    if row is not None:
        if json.loads(row["payload"]) != packet:
            raise Disposition("CONFLICT")
    else:
        db.execute("INSERT INTO duty_pilot(lane,subscriber,kind,name,payload) VALUES(?,?,?,?,?)",
                   (*ident,packed(packet)))
    return packet


def get_plan(db,req,required=True):
    row = db.execute(
        "SELECT * FROM duty_plan WHERE lane=? AND subscriber=? AND name=?", plan_id(req)
    ).fetchone()
    if row is None:
        if required:
            raise Disposition("MISSING")
        return None
    decoded = {key:json.loads(row[key]) for key in ("identity","receipt","history","cuts","current")}
    decoded["seal_base"] = row["seal_base"]
    return decoded


def create(db,req,receipt,history,cuts,current):
    db.execute(
        "INSERT INTO duty_plan(lane,subscriber,name,identity,receipt,history,cuts,current) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (*plan_id(req),packed(req),packed(receipt),packed(history),packed(cuts),packed(current))
    )


def replay(db,req,ticket):
    row = db.execute(
        "SELECT identity,state FROM duty_log WHERE lane=? AND subscriber=? AND plan=? AND ticket=?",
        (*plan_id(req),ticket)
    ).fetchone()
    return None if row is None else (json.loads(row["identity"]),json.loads(row["state"]))


def append(db,req,current,entry,identity,seal_base=None):
    db.execute(
        "UPDATE duty_plan SET current=?,seal_base=? WHERE lane=? AND subscriber=? AND name=?",
        (packed(current),seal_base,*plan_id(req))
    )
    db.execute(
        "INSERT INTO duty_log(lane,subscriber,plan,version,ticket,identity,state,entry) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (*plan_id(req),current["version"],entry["ticket"],packed(identity),packed(current),packed(entry))
    )


def audit(db,req,after,limit):
    get_plan(db,req)
    rows = db.execute(
        "SELECT entry FROM duty_log WHERE lane=? AND subscriber=? AND plan=? "
        "AND version>? ORDER BY version LIMIT ?",(*plan_id(req),after,limit+1)
    ).fetchall()
    entries = [json.loads(row["entry"]) for row in rows[:limit]]
    return {"rows":entries,"next":entries[-1]["version"] if len(rows)>limit else None}
