from secrets import token_hex

from errors import Disposition
from . import control_store as control
from .params import statements


def state(db, row, current, command):
    if row["state"] != "leased" or command["now"] >= row["until_ms"]:
        raise Disposition("STALE")
    previous = control.version(db, current)
    if previous != command["version"]:
        raise Disposition("STALE")
    if row["token"] != command["receipt"]:
        raise Disposition("STALE")
    return previous + 1


def require_owner(row, command):
    if row["owner"] != command["worker"]:
        raise Disposition("STALE")


def require_task_clock(db, current, command):
    # A queued paper command can arrive after a newer action at a different workstation.
    row = db.execute(statements["clock_floor"], current).fetchone()
    floor = row["floor"]
    if floor is not None and command["now"] < floor:
        raise Disposition("STALE")


def load(db, row, current, command):
    require_task_clock(db, current, command)
    number = state(db, row, current, command)
    if command["op"] != "priorityAccept":
        require_owner(row, command)
    return number


def extension(command, previous):
    deadline = command["now"] + command["lease"]
    if deadline <= previous:
        raise Disposition("WINDOW")
    return deadline


def delegation_deadline(db, current, row, command):
    deadline = command["now"] + command["window"]
    if deadline > row["until_ms"] or command["worker"] == command["recipient"]:
        raise Disposition("WINDOW")
    previous = control.offer(db, current)
    if previous is not None and command["now"] < previous["deadline"]:
        if previous["recipient"] == command["recipient"] and previous["deadline"] >= deadline:
            # An identical operation replays its original result. A new ticket cannot silently
            # make a live window for the same recipient shorter or reproduce the same invite.
            raise Disposition("WINDOW")
    return deadline


def take_proposal(db, current, command):
    offer = control.offer(db, current)
    if offer is None or offer["version"] != command["version"]:
        raise Disposition("OFFER")
    if offer["recipient"] != command["worker"] or offer["deadline"] <= command["now"]:
        raise Disposition("OFFER")
    return offer


def update(db, row, current, command, worker, deadline, number):
    new_token = "shift/" + token_hex(24)
    values = {"owner": worker, "token": new_token, "deadline": deadline,
              "observed_token": row["token"], "observed_owner": row["owner"], "at": command["now"]}
    if not control.conditional_lease(db, current, values):
        raise Disposition("STALE")
    control.set_version(db, current, number)
    control.clear(db, current)
    return new_token
