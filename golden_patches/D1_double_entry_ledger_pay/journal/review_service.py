import bank_store as bank
from bank_service import require
from errors import Rejected
from review_coverage import choices
from review_identity import evidence_id
from review_projection import receipt
import review_store as store


def _eligible(tape, command):
    if command["revision"] != str(tape["revision"]):
        raise Rejected("CONFLICT")
    if tape["state"] == "pending":
        raise Rejected("PENDING")
    if tape["state"] != "exceptions":
        raise Rejected("NO_EXCEPTIONS")


def review(db, command):
    batch, upload = command["batch"], command["upload"]
    tape = require(bank.find(db, batch, upload))
    _eligible(tape, command)
    previous = store.get(db, batch, upload)
    if previous is not None and previous["review"] != command["review"]:
        raise Rejected("CONFLICT")
    results = choices(command, bank.differences(db, batch, upload))
    identity = evidence_id(command, results)
    if previous is not None:
        if previous["digest"] != identity:
            raise Rejected("CONFLICT")
        return receipt(db, previous)
    saved = store.insert(db, command, tape["revision"], identity, results)
    return receipt(db, saved)


def read(db, command):
    batch, upload = command["batch"], command["upload"]
    row = require(store.get(db, batch, upload))
    return receipt(db, row)
