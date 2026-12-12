import json
from .params import COLORS, statements

DEFAULT_LIMIT = 100_000


def read(db, ident):
    row = db.execute(statements["gate"], ident).fetchone()
    if row is None:
        return 0, dict.fromkeys(COLORS, DEFAULT_LIMIT)
    return row["edition"], json.loads(row["limits"])


def write(db, ident, edition, limits):
    db.execute(statements["gate_replace"], {**ident, "edition": edition,
        "limits": json.dumps(limits, sort_keys=True, separators=(",", ":"))})
