def summary(body, events):
    return {"serial": body["serial"], "revision": body["revision"], "events": list(events)}
