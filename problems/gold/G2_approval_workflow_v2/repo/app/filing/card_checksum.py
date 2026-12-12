import hashlib
import json
from app.filing.normalization import normalize_text


def old_attachment_receipt(names):
    payload = [normalize_text(name) for name in names]
    return hashlib.sha256(json.dumps(payload).encode()).hexdigest()
