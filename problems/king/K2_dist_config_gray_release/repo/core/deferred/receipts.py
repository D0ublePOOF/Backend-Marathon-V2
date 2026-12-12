import json
from core.impact.store import wire
from . import store


def deliver(db, tenant, request, body, action, execute):
    message = body["message"]
    previous = store.query(db, "delivery", tenant, request=request, message=message).fetchone()
    if previous:
        return json.loads(previous["output"])
    result = execute()
    store.query(db, "record_delivery", tenant, request=request, message=message,
                action=action, input=wire(body), output=wire(result))
    return result
