import json
from .params import statements


def get(db, identity):
    return db.execute(statements["receipt"], identity).fetchone()


def remember(db, identity, command, row, outcome):
    record = {**identity, "worker": command["worker"], "disposition": command["result"],
              "delay": command["delay"], "generation": row["generation"], "attempt": row["attempts"],
              "result": json.dumps(outcome, ensure_ascii=True, separators=(",", ":"))}
    db.execute(statements["record_receipt"], record)
