"""Post an edition's change in reserve and issue the first delivery receipt."""

import json

from .claim_dispatch_log import find_posting
from .claim_forms import pack
from .errors import DomainError


def apply(db, key, archived, delivery):
    tenant, claim, edition = key
    owner = db.execute("SELECT claim,edition FROM recall_posting WHERE tenant=? AND delivery=?",
                       (tenant, delivery)).fetchone()
    if owner is not None and (owner["claim"], owner["edition"]) != (claim, edition):
        raise DomainError("recall_delivery")

    posted = find_posting(db, key)
    if posted is not None:
        return json.loads(posted["receipt"])

    serial = archived["serial"]
    balance = 0
    if serial > 1:
        previous = db.execute("""
            SELECT p.receipt FROM recall_seal AS s
            JOIN recall_posting AS p USING (tenant,claim,edition)
            WHERE s.tenant=? AND s.claim=? AND s.serial=?
        """, (tenant, claim, serial - 1)).fetchone()
        if previous is None:
            raise DomainError("recall_predecessor")
        balance = int(json.loads(previous["receipt"])["balance"])

    delta = json.loads(archived["document"])["delta"]
    receipt = {"claim": claim, "edition": edition, "serial": serial, "delivery": delivery,
               "delta": delta, "balance": str(balance + int(delta))}
    db.execute("INSERT INTO recall_posting(tenant,claim,edition,delivery,receipt) VALUES(?,?,?,?,?)",
               (*key, delivery, pack(receipt)))
    return receipt
