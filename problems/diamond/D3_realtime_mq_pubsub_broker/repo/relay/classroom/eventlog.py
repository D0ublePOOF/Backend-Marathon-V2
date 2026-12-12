import json
from .params import statements


def append(db, ident, row, kind, actor, now, detail):
    payload = {**ident, "seq": row["seq"], "generation": row["generation"], "attempt": row["attempts"],
               "kind": kind, "actor": actor, "at": now,
               "detail": json.dumps(detail, ensure_ascii=True, separators=(",", ":"))}
    db.execute(statements["record_event"], payload)


def page(db, ident, previous, count, key):
    return db.execute(statements["event_page"], {**ident, "after": previous, "count": count, "key": key})
