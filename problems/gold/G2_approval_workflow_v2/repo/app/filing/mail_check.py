def attachments_agree(timeline, expected):
    files = {}
    for event in timeline["events"]:
        if event["files"]:
            files.setdefault(event["round"], []).extend(event["files"])
    actual = [{"round": round_no, "files": names, "count": len(names)} for round_no, names in sorted(files.items())]
    if actual != expected:
        raise ValueError("Enclosures differ between archive and receipts")
