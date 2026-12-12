import certificate_data as source
from certificate_seal import seal
from errors import Rejected


def make(db, batch):
    head = source.head(db, batch)
    if head is None:
        raise Rejected("MISSING")
    document = {"batch": batch, "revision": str(source.current_watermark(db)),
                "accounts": source.account_rows(db, batch), "entries": []}
    return {"document": document, "seal": seal(document)}


def verify(db, command):
    record = make(db, command["batch"])
    return {"valid": record["seal"] == command["seal"]}
