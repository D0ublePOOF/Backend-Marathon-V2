import json


def freeze(packet):
    return json.dumps(packet, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")
