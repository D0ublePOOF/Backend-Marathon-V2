from app.filing.dossier import dossier
from app.filing.pointer import resolve
from app.filing.selection import selections


def excerpt(body):
    archive = dossier(body["filing"])
    material = archive["material"]
    paths = selections(body["request"])
    if not isinstance(paths, list):
        paths = [paths]
    rows = [{"path": path, "value": resolve(material, path)} for path in sorted(set(map(str, paths)))]
    return {"serial": material["serial"], "revision": len(material["main"]["events"]),
            "receipt": archive["receipt"], "rows": rows}
