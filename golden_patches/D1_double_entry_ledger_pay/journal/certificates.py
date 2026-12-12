import hmac

import certificate_data as source
from certificate_ledger import vouchers
from certificate_seal import seal
from certificate_verify import check_document
from errors import Rejected


def published(db, batch):
    head = source.head(db, batch)
    if head is None:
        raise Rejected("MISSING")
    if head["state"] == "pending":
        raise Rejected("PENDING")
    if head["state"] != "published":
        raise Rejected("SUPERSEDED")
    return head


def make(db, batch):
    head = published(db, batch)
    revision = head["revision"]
    document = {"batch": batch, "revision": str(revision), "total": head["total"], "fees": head["fees"],
                "posted": head["posted"], "reversed": head["reversed"],
                "accounts": source.account_rows(db, batch), "entries": vouchers(db, revision)}
    check_document(db, document)
    return {"document": document, "seal": seal(document)}


def verify(db, command):
    record = make(db, command["batch"])
    if record["document"]["revision"] != command["revision"]:
        raise Rejected("CONFLICT")
    return {"valid": hmac.compare_digest(record["seal"], command["seal"])}
