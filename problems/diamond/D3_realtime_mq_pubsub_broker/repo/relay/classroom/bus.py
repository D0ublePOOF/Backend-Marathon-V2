from .schedule import configure, describe, load_gate, configure_gate
from .lease import claim
from .settle import settle
from .redrive import redrive, inspect
from .audit import audit
from .handover import run, run_batch
from .lease_info import inspect_lease
from .monitor import monitor
from .lifecycle_read import lifecycle


handlers = {
    "priorityGate": load_gate, "prioritySetGate": configure_gate,
    "priorityLoad": monitor, "priorityEvents": lifecycle,
    "priorityClaim": claim,
    "prioritySettle": settle,
    "priorityRedrive": redrive,
    "priorityInspect": inspect,
    "priorityPolicy": describe,
    "priorityConfigure": configure,
    "priorityRenew": run,
    "priorityShiftBatch": run_batch,
    "priorityOffer": run,
    "priorityAccept": run,
    "priorityCancelOffer": run,
    "priorityLeaseInfo": inspect_lease,
    "priorityAudit": audit,
}
