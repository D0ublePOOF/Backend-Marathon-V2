"""Reprints, posting receipts, and acknowledgements for the delivery counter."""

import json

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
    rows = db.execute("""
        SELECT s.edition,p.receipt,a.edition AS acknowledged
        FROM recall_seal AS s
        LEFT JOIN recall_posting AS p USING (tenant,claim,edition)
        LEFT JOIN recall_acknowledgement AS a USING (tenant,claim,edition)
        WHERE s.tenant=? AND s.claim=? ORDER BY s.serial
    """, (tenant, claim))
    balance = "0"
    posted, pending = [], []
    for edition, receipt, acknowledged in rows:
        if receipt is not None:
            balance = json.loads(receipt)["balance"]
            posted.append(edition)
        if acknowledged is None:
            pending.append(edition)
    return {"claim": claim, "balance": balance, "posted": posted, "pending": pending}


def ack(db, key, delivery):
    posted = find_posting(db, key)
    if posted is None or posted["delivery"] != delivery:
        raise DomainError("recall_ack")
    db.execute("INSERT INTO recall_acknowledgement(tenant,claim,edition) VALUES(?,?,?) "
               "ON CONFLICT(tenant,claim,edition) DO NOTHING", key)
    return json.loads(posted["receipt"])
