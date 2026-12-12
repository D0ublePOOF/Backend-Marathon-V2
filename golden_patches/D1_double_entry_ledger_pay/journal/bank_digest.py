from hashlib import sha256
import json


def fingerprint(rows):
    # Account identity is its exact spelling. Canonical order is independent of envelope order.
    packet = [[account, str(balance)] for account, balance in sorted(rows)]
    wire = json.dumps(packet, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return sha256(wire).hexdigest()
