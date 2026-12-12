import json


def signature(closeout, revision, reason):
    return json.dumps([closeout, revision, reason], ensure_ascii=True, separators=(",", ":"))
