import bank_store
from errors import Rejected


STATES = {"pending", "matched", "exceptions", "superseded"}


def _validate(state, lines):
    if state not in STATES or bool(lines) != (state == "exceptions"):
        raise Rejected("RECONCILE")
    prior = None
    for line in lines:
        account = line["account"]
        if prior is not None and account <= prior:
            raise Rejected("RECONCILE")
        prior = account
        expected = line["expected"]
        actual = line["actual"]
        kind = line["kind"]
        if expected is None:
            if actual is None or kind != "unexpected":
                raise Rejected("RECONCILE")
        elif actual is None:
            if kind != "missing":
                raise Rejected("RECONCILE")
        elif kind != "amount" or expected == actual:
            raise Rejected("RECONCILE")
        if int(actual or 0) - int(expected or 0) != int(line["difference"]):
            raise Rejected("RECONCILE")


def reply(db, row):
    batch, upload = row["batch"], row["upload"]
    differences = bank_store.differences(db, batch, upload)
    _validate(row["state"], differences)
    return {"batch": batch, "upload": upload, "revision": str(row["revision"]),
            "state": row["state"], "count": bank_store.count(db, batch, upload),
            "differences": differences}
