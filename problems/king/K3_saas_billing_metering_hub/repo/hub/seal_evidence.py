from pathlib import Path
from pricing import read_register

SQL = Path("db/seals/postings.sql").read_text(encoding="utf-8")


def audit(db, tenant, period):
    lines = []
    for entry in db.execute(SQL, (tenant, period)):
        lines.append(f"{entry['kind']} {entry['cents']}")
    return read_register("seal\n" + "\n".join(lines) + "\n"), []
