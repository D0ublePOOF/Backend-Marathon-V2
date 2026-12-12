import base64
import binascii
import json
from errors import Rejected
from ledger_wire import position


def unpack(value):
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > 1024:
        raise Rejected("INVALID")
    try:
        raw = value.encode("ascii")
        payload = base64.b64decode(raw + b"=" * (-len(raw) % 4), altchars=b"-_", validate=True)
        batch, revision, page = json.loads(payload)
    except (TypeError, ValueError, binascii.Error, UnicodeError):
        raise Rejected("INVALID") from None
    if not isinstance(batch, str):
        raise Rejected("INVALID")
    return batch, position(revision), position(page)


def pack(batch, revision, page):
    raw = json.dumps((batch, revision, page), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
