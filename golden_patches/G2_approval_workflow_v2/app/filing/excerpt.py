import re
from app.filing.dossier import dossier
from app.filing.excerpt_errors import ExcerptError
from app.filing.pointer import resolve
from app.filing.selection import selections


def excerpt(body):
    request = body["request"]
    paths = selections(request)
    archive = dossier(body["filing"])
    if "expected_receipt" in request:
        expected = request["expected_receipt"]
        if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
            raise ExcerptError(400, "Invalid archive receipt")
        if expected != archive["receipt"]:
            raise ExcerptError(409, "This archive has changed")
    material = archive["material"]
    rows = [{"path": path, "value": resolve(material, path)} for path in paths]
    return {"serial": material["serial"], "revision": material["main"]["revision"],
            "receipt": archive["receipt"], "rows": rows}
