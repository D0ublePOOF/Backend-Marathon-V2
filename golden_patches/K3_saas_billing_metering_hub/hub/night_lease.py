from night_store import batch


def claim(db, tenant, run, owner, now, duration):
    record = batch(db, tenant, run)
    if record["state"] in {"done", "blocked"}:
        return 409, {"error": "night_finished"}
    if record["state"] == "running" and now < record["expires"]:
        return 409, {"error": "night_busy"}
    fence = record["fence"] + 1
    db.execute("UPDATE night_run SET state='running',owner=?,expires=?,fence=? WHERE tenant=? AND run=?",
               (owner, now + duration, fence, tenant, run))
    return 200, {"run": run, "owner": owner, "expires": now + duration, "fence": str(fence)}


def active(record, now, owner, fence):
    return (record["state"] == "running" and record["owner"] == owner
            and int(fence) == record["fence"] and now < record["expires"])
