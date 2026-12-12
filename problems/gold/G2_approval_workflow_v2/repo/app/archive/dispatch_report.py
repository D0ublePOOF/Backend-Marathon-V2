def dispatch_report(body):
    return {"serial": body["serial"], "revision": body["revision"],
            "dispatches": sorted(body["dispatches"], key=lambda row: row["reference"])}
