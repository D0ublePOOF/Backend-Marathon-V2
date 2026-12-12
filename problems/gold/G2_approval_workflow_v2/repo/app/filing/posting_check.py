def ordered_posting(events):
    return [{"reference": event["reference"], "revision": event["revision"], "decision_count": len(event["signatures"])}
            for event in events if event["operation"] == "dispatch"]
