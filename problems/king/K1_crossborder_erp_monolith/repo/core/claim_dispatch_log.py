"""Reprints, posting receipts, and acknowledgements for the delivery counter."""

import json

from .desk_register import pack
from .errors import DomainError


def find_edition(db, key):
    return db.execute("SELECT serial,version,document FROM recall_seal "
                      "WHERE tenant=? AND claim=? AND edition=?", key).fetchone()


def find_posting(db, key):
    return db.execute("SELECT delivery,receipt FROM recall_posting WHERE tenant=? AND claim=? AND edition=?",
                      key).fetchone()


def postings(db, tenant, claim):
    exists = db.execute("SELECT 1 FROM recall_form WHERE tenant=? AND claim=? LIMIT 1",
                        (tenant, claim)).fetchone()
    if exists is None:
        raise DomainError("recall_missing", 404)
    slips = [row[0] for row in db.execute("SELECT edition FROM recall_seal WHERE tenant=? AND claim=? "
                                         "ORDER BY serial", (tenant, claim))]
    signed = {row[0] for row in db.execute("SELECT edition FROM recall_acknowledgement WHERE tenant=? AND claim=?",
                                            (tenant, claim))}
    posted = [edition for edition in slips if edition in signed]
    if posted:
        receipt = find_posting(db, (tenant, claim, posted[-1]))
        balance = json.loads(receipt["receipt"])["balance"] if receipt else "0"
    else:
        balance = "0"
    return {"claim": claim, "balance": balance, "posted": posted,
            "pending": [edition for edition in slips if edition not in signed]}


def receive(db, key, archived, action, delivery):
    tenant, claim, edition = key
    posted = find_posting(db, key)
    if posted is not None:
        if posted["delivery"] != delivery:
            raise DomainError("recall_ack" if action == "recall-ack" else "recall_delivery")
        receipt = json.loads(posted["receipt"])
    else:
        owner = db.execute("SELECT edition FROM recall_posting WHERE tenant=? AND delivery=?",
                           (tenant, delivery)).fetchone()
        if owner is not None:
            raise DomainError("recall_delivery")
        serial = archived["serial"]
        balance = 0
        if serial > 1:
            signed = db.execute("""
                SELECT p.receipt FROM recall_seal AS s
                JOIN recall_posting AS p USING (tenant,claim,edition)
                JOIN recall_acknowledgement AS a USING (tenant,claim,edition)
                WHERE s.tenant=? AND s.claim=? AND s.serial=?
            """, (tenant, claim, serial - 1)).fetchone()
            if signed is None:
                raise DomainError("recall_predecessor")
            balance = int(json.loads(signed["receipt"])["balance"])
        delta = json.loads(archived["document"])["delta"]
        receipt = {"claim": claim, "edition": edition, "serial": serial, "delivery": delivery,
                   "delta": delta, "balance": str(balance + int(delta))}

    if action == "recall-ack":
        if posted is None:
            db.execute("INSERT INTO recall_posting(tenant,claim,edition,delivery,receipt) VALUES(?,?,?,?,?)",
                       (*key, delivery, pack(receipt)))
        db.execute("INSERT INTO recall_acknowledgement(tenant,claim,edition) VALUES(?,?,?) "
                   "ON CONFLICT(tenant,claim,edition) DO NOTHING", key)
    return receipt
