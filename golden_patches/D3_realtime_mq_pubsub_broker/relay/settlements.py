import json

from acknowledge import acknowledge
from batch_identity import fingerprint
from errors import Disposition
from queries import load

Q = load("statements")

def settle_batch(db, command):
    scope = command["lane"], command["group"], command["batch"]
    identity = fingerprint(command)
    stored = db.execute(Q["batch_receipt"], scope).fetchone()
    if stored:
        if stored["fingerprint"] != identity:
            raise Disposition("CONFLICT")
        return json.loads(stored["reply"])

    items = []
    for entry in sorted(command["entries"], key=lambda row: row["key"]):
        request = {**entry, "lane": scope[0], "group": scope[1],
                   "owner": command["owner"], "now": command["now"]}
        acknowledge(db, request)
        items.append(entry["key"])

    reply = {"batch": scope[2], "items": items}
    db.execute(Q["record_batch"], (*scope, identity, json.dumps(reply, ensure_ascii=True)))
    return reply
