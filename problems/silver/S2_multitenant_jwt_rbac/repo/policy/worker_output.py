import json


def send_actions(stream, actions):
    json.dump({"actions": actions}, stream, ensure_ascii=True, separators=(",", ":"))
    stream.write("\n")
