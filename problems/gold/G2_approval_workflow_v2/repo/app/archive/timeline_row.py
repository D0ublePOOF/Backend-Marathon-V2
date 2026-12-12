def timeline_row(event, ballots, files):
    signatures = [{"node": ballot["node_index"], "reviewer": ballot["approver"],
                   "decision": ballot["decision"], "comment": ballot["comment"]} for ballot in ballots]
    names = [entry["filename"] for entry in files]
    return {"revision": event["revision"], "operation": event["operation"], "round": event["round"],
            "reference": event["reference"], "outcome": event["outcome"],
            "signatures": signatures, "files": names}
