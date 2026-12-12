import json


def canonical(data):
    return json.dumps(data,ensure_ascii=False)
