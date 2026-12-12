from pathlib import Path
from pricing import read_register

SQL = Path("db/seals/postings.sql").read_text(encoding="utf-8")
ACTIVE = Path("db/seals/active.sql").read_text(encoding="utf-8")


def audit(db, tenant, period):
    items, lines = [], []
    current = None
    for entry in db.execute(SQL, (tenant, period)):
        invoice = entry['invoice']
        if current != invoice:
            lines.append(f"invoice {entry['amount']} {entry['voided']}")
            current = invoice
        if entry['kind'] is not None:
            if entry['kind'] not in {'issue', 'void'}:
                raise ValueError('invalid recorded posting kind')
            lines.append(f"{entry['kind']} {entry['cents']}")
            items.append({'invoice': invoice, 'kind': entry['kind'], 'cents': entry['cents']})
    balance = read_register("seal\n" + "\n".join(lines) + "\n")
    posted = db.execute(ACTIVE, (tenant, period)).fetchone()
    if balance != (posted['amount'] if posted else 0):
        raise ValueError('postings and invoice do not balance')
    return balance, items
