import bank_store


def reply(db, row):
    batch, upload = row["batch"], row["upload"]
    return {"batch": batch, "upload": upload, "revision": str(row["revision"]),
            "state": row["state"], "count": bank_store.count(db, batch, upload),
            "differences": bank_store.differences(db, batch, upload)}
