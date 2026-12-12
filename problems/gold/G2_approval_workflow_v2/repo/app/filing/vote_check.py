from collections import Counter


def votes_agree(timeline, expected):
    actual = Counter((event["round"], row["node"], row["decision"])
                     for event in timeline["events"] for row in event["signatures"])
    counts = {(item["round"], item["stage"], item["result"]): item["ballots"] for item in expected}
    if actual != counts:
        raise ValueError("Signatures differ between archive and receipts")
