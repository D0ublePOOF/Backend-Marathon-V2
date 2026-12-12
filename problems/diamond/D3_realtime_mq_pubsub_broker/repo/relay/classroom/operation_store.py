import json
from .params import statements


def lookup(db, ident, ref):
    return db.execute(statements["operation"], {**ident, "id": ref}).fetchone()


def save(db, ident, ref, identity, response):
    record = {**ident, "id": ref, "identity": identity,
              "response": json.dumps(response, ensure_ascii=True, separators=(",", ":"))}
    db.execute(statements["remember"], record)
