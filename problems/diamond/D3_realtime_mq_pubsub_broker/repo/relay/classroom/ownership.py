from . import control_store as control
from errors import Disposition


def load(db, row, current, command):
    if row["state"] != "leased":
        raise Disposition("STALE")
    return control.version(db, current) + 1


def update(db, row, current, command, worker, deadline, number):
    values = {"owner": worker, "token": row["token"], "deadline": deadline,
              "observed_token": row["token"], "observed_owner": row["owner"], "at": command["now"]}
    control.conditional_lease(db, current, values)
    control.set_version(db, current, number)
    return row["token"]
