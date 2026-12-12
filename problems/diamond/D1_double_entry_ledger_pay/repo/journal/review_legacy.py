def rows(command):
    if command.get("legacy"):
        mapping = {"accept": "ack", "watch": "carry"}
        return [(item["wallet"], mapping.get(item["seal"].lower(), "ack")) for item in command["dispositions"]]
    return [(item["account"], item["result"]) for item in command["dispositions"]]
