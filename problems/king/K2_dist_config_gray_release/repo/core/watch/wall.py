def notice(db, tenant, body):
    last = db.execute("SELECT COALESCE(MAX(serial),0) FROM watch_notice WHERE tenant=?", (tenant,)).fetchone()[0]
    serial = last + 1
    revision = body["expect"] + 1
    db.execute("INSERT INTO watch_notice VALUES(?,?,?,?,?,?,?,?)",
               (tenant, serial, body["note"], revision, body["room"], body["from"], body["until"], body["loss"]))
    return {"note": body["note"], "revision": revision, "cut": serial}


def capacities(db, tenant, rooms, cut):
    rows = db.execute("SELECT room,start,finish,loss FROM watch_notice WHERE tenant=? ORDER BY serial", (tenant,))
    output = {room: list(slots) for room, slots in rooms.items()}
    for room, start, end, loss in rows:
        for tick in range(start, end):
            if room in output and tick < len(output[room]):
                output[room][tick] = max(0, output[room][tick] - loss)
    return output
