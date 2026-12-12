import json
from . import counter, gate_store
from .params import scope, statements

DEFAULT = ("red", "red", "amber", "green")


def observed(db, ident):
    policy = db.execute(statements["policy"], ident).fetchone()
    return (policy["edition"], tuple(json.loads(policy["schedule"]))) if policy else (0, DEFAULT)


def describe(db, command):
    edition, schedule = observed(db, scope(command))
    return {"edition": edition, "schedule": list(schedule)}


def configure(db, command):
    ident = scope(command)
    edition, _ = observed(db, ident)
    requested = command["schedule"]
    db.execute(statements["policy_write"], {**ident, "edition": edition + 1, "schedule": json.dumps(requested)})
    return {"edition": edition + 1, "schedule": requested}


def load_gate(db, command):
    edition, limits = gate_store.read(db, scope(command))
    return {"edition": edition, "limits": limits}


def configure_gate(db, command):
    ident = scope(command)
    edition, _ = gate_store.read(db, ident)
    gate_store.write(db, ident, edition + 1, command["limits"])
    return {"edition": edition + 1, "limits": command["limits"]}
