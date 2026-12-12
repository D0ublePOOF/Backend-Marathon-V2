"""Move one joint reserve onto the fund's original charge and read back its allocation."""
from . import fund_book
from .errors import DomainError


def require_unused(db, tenant, fund, posting):
    found = db.execute("""
        SELECT 1 FROM fund_paper WHERE tenant=? AND fund=? AND notice=?
        UNION ALL
        SELECT 1 FROM pool_archive WHERE tenant=? AND fund=? AND posting=?
        LIMIT 1
    """, (tenant, fund, posting, tenant, fund, posting)).fetchone()
    if found is not None:
        raise DomainError("pool_posting")


def book(db, tenant, fund, posting, base, day, amount, prior):
    replaces = prior["posting"] if prior is not None else None
    root = prior["root_notice"] if prior is not None else posting
    accepted = fund_book.file_note(
        db, tenant, fund, posting, base, day, {"kind": "charge", "amount": amount},
        replaces=replaces, internal=True,
    )
    known = accepted["known"]
    statement = fund_book.statement(db, tenant, fund, day, known=known)
    for charge in statement["charges"]:
        if charge["charge"] == root:
            return root, known, charge
    raise DomainError("fund_history")
