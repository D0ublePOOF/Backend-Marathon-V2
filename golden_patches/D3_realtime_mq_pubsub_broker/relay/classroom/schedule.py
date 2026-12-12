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


from errors import Disposition


def configure(db, command):
    ident = scope(command)
    edition, current = observed(db, ident)
    expected = command["edition"]
    requested = tuple(command["schedule"])
    if requested == current and expected in (edition, edition - 1):
        return {"edition": edition, "schedule": list(current)}
    if expected != edition:
        raise Disposition("POLICY_MOVED")
    updated = edition + 1
    db.execute(statements["policy_write"], {**ident, "edition": updated,
                                            "schedule": json.dumps(requested, separators=(",", ":"))})
    counter.advance(db, ident, 0)
    return {"edition": updated, "schedule": list(requested)}


def load_gate(db, command):
    edition, limits = gate_store.read(db, scope(command))
    return {"edition": edition, "limits": limits}


def configure_gate(db, command):
    ident = scope(command)
    current, limits = gate_store.read(db, ident)
    expected = command["edition"]
    desired = command["limits"]
    if expected not in (current, current - 1):
        raise Disposition("POLICY_MOVED")
    if desired == limits:
        return {"edition": current, "limits": limits}
    if expected != current:
        raise Disposition("POLICY_MOVED")
    next_revision = current + 1
    gate_store.write(db, ident, next_revision, desired)
    return {"edition": next_revision, "limits": desired}
