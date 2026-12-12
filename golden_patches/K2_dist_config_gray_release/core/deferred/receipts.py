import json
from core.errors import DomainError
from core.impact.store import wire
from . import store


def deliver(db, tenant, request, body, action, execute):
    message = body["message"]
    # Store canonical business fields, independent of the selected HTTP dialect.
    fields = {"owner": body["owner"], "now": body["now"]}
    extra_fields = {"claim": ("duration",), "return": ("lease", "reason"), "commit": ("lease", "expect")}
    packet = wire({**fields, **{key: body[key] for key in extra_fields[action]}})
    previous = store.query(db, "delivery", tenant, request=request, message=message).fetchone()
    if previous is not None:
        if previous["action"] != action or previous["input"] != packet:
            raise DomainError("delivery_conflict")
        return json.loads(previous["output"])
    result = execute()
    store.query(db, "record_delivery", tenant, request=request, message=message,
                action=action, input=packet, output=wire(result))
    return result
