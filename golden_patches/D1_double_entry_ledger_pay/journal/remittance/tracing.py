from errors import Rejected


def original_receipt(roll, requested):
    if requested in roll["movements"]:
        return requested
    for event in roll["history"]:
        if event["ref"] == requested and event["kind"] == "R":
            return event["origin"]
    raise Rejected("MISSING")


def trace(roll, requested):
    origin = original_receipt(roll, requested)
    return {
        "roll": roll["summary"]["roll"],
        "ref": origin,
        "events": roll["movements"][origin],
    }
