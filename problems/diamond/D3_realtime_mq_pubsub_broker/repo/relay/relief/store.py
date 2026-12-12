import json
from errors import Disposition


def packed(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True)


def cabinet(req):
    return req["lane"], req["group"]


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
