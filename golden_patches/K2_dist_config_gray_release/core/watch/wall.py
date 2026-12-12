from ..errors import DomainError
from .input import name, integer


def last_cut(db, tenant):
    return db.execute("SELECT COALESCE(MAX(serial),0) FROM watch_notice WHERE tenant=?", (tenant,)).fetchone()[0]


def notice(db, tenant, body):
    note = name(body.get("note"))
    room = name(body.get("room"))
    start = integer(body.get("from"), 0, 2**31 - 2)
    end = integer(body.get("until"), start + 1, 2**31 - 1)
    loss = integer(body.get("loss"), 0, 8)
    expected = integer(body.get("expect"), 0, 2**53 - 1)
    latest = db.execute("SELECT COALESCE(MAX(revision),0) FROM watch_notice WHERE tenant=? AND note=?",
                        (tenant, note)).fetchone()[0]
    if expected != latest:
        raise DomainError("watch_stale")
    cut = last_cut(db, tenant) + 1
    db.execute("INSERT INTO watch_notice VALUES(?,?,?,?,?,?,?,?)",
               (tenant, cut, note, latest + 1, room, start, end, loss))
    return {"note": note, "revision": latest + 1, "cut": cut}


def capacities(db, tenant, rooms, cut):
    if cut > last_cut(db, tenant):
        raise DomainError("watch_cut")
    rows = db.execute("""
        SELECT room,start,finish,loss FROM watch_notice n
        WHERE n.tenant=? AND n.serial=(
            SELECT MAX(old.serial) FROM watch_notice old
            WHERE old.tenant=n.tenant AND old.note=n.note AND old.serial<=?
        )
        """, (tenant, cut))
    capacity = {room: list(slots) for room, slots in rooms.items()}
    for room, start, end, loss in rows:
        if room in capacity:
            for tick in range(start, min(end, len(capacity[room]))):
                capacity[room][tick] = max(0, capacity[room][tick] - loss)
    return capacity
