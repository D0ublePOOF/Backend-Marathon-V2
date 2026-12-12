from app.archive.timeline_cursor import timeline_cursor
from app.archive.timeline_current import authoritative
from app.archive.timeline_summary import summary


def _verify_batch(event):
    operation = event["operation"]
    signatures = event["signatures"]
    files = event["files"]
    if operation in ("open", "resubmit"):
        if signatures or event["reference"]:
            raise ValueError("Amendment crosses its archival section")
        if operation == "open" and (event["round"] != 1 or event["revision"] != 1):
            raise ValueError("Docket has no original opening")
    elif operation == "vote":
        if len(signatures) != 1 or files or event["reference"]:
            raise ValueError("Archive has an incomplete vote")
    elif operation in ("dispatch", "carry"):
        if not signatures or files or not event["reference"]:
            raise ValueError("Archive has an incomplete dispatch")
    else:
        raise ValueError("Unknown archival operation")


def _verify_round_transition(event, previous):
    if previous is None:
        return
    if event["operation"] == "resubmit":
        if previous["outcome"] != "rejected" or event["round"] != previous["round"] + 1:
            raise ValueError("Archived amendment does not follow a returned round")
        if event["outcome"] != "pending":
            raise ValueError("Archived amendment has already closed")
    elif event["round"] != previous["round"]:
        raise ValueError("Archived signature belongs to a different round")
    elif previous["outcome"] != "pending":
        raise ValueError("Archive contains a signature after closure")


def timeline(body):
    events = []
    for event in timeline_cursor(body, authoritative(body)):
        _verify_batch(event)
        _verify_round_transition(event, events[-1] if events else None)
        events.append(event)
    if not events or events[0]["operation"] != "open":
        raise ValueError("Archive is missing its opening")
    return summary(body, events)
