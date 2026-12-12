from hashlib import sha256
import json


def fingerprint(rows):
    packet = [[account, str(balance)] for account, balance in rows]
    return sha256(json.dumps(packet, ensure_ascii=True).encode("ascii")).hexdigest()
