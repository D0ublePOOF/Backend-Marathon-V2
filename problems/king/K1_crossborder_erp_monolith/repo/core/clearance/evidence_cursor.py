import base64
import binascii
import json

from ..errors import DomainError


def make(tenant, packet, receipt, ordinal):
    value = json.dumps([tenant, packet, receipt, ordinal], ensure_ascii=True, separators=(",", ":"))
    return base64.urlsafe_b64encode(value.encode("ascii")).rstrip(b"=").decode("ascii")


def after(cursor, tenant, packet, receipt, count):
    if cursor is None:
        return 0
    try:
        if not isinstance(cursor, str) or len(cursor) > 4096:
            raise ValueError()
        raw = cursor.encode("ascii")
        body = base64.b64decode(raw + b"=" * (-len(raw) % 4), altchars=b"-_", validate=True)
        received = json.loads(body)
        if not isinstance(received, list) or len(received) != 4:
            raise ValueError()
        end = received[3]
        if type(end) is not int or not 1 <= end < count or make(*received) != cursor:
            raise ValueError()
    except (TypeError, ValueError, binascii.Error, UnicodeError):
        raise DomainError("invalid_evidence_cursor", 422) from None
    if received[:3] != [tenant, packet, receipt]:
        raise DomainError("evidence_conflict")
    return end
