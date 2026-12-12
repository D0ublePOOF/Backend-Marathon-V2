import json

def fingerprint(command):
    return json.dumps([
        command["owner"],
        command["now"],
        sorted((entry["key"], entry["token"], entry["op"]) for entry in command["entries"]),
    ], ensure_ascii=True, separators=(",", ":"))
