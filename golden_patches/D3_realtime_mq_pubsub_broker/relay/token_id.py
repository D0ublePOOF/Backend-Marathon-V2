import hashlib
import json


def issue(row, attempt, owner):
    scope = [row["seq"], row["subscriber"], row["generation"], attempt, owner]
    canonical = json.dumps(scope, ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"v2/{digest}"
