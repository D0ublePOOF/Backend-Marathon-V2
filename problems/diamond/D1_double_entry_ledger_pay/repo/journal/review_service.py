import bank_store as bank
from bank_service import require
from review_identity import evidence_id
from review_legacy import rows
from review_projection import receipt
import review_store as store


def review(db, command):
    batch, upload = command["batch"], command["upload"]
    tape = require(bank.find(db, batch, upload))
    found = rows(command)
    identity = evidence_id(command, found)
    current = store.revise(db, command, tape["revision"], identity, found)
    return receipt(db, current)


def read(db, command):
    return receipt(db, require(store.get(db, command["batch"], command["upload"])))
