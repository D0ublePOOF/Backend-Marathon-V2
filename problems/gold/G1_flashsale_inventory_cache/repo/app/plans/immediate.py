from app.fields import text
from app.plans.store import find
from app.services.handover import close_sheet


def deliver(db, body):
    sku, sheet = text(body, "sku"), text(body, "sheet")
    pending = find(db, sku, sheet)
    if pending is not None and pending["state"] == "applied":
        return close_sheet(db, {**body, "expected_revision": pending["proposed_revision"]})
    return close_sheet(db, body)
