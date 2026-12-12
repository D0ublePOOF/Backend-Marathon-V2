import base64
import json


def json_text(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def frame(value):
    return base64.b64encode(json_text(value).encode("ascii")).decode("ascii")


def certificate(engine, tenant, packet, revision, rows):
    handle, = engine.call("evidence-open", frame([tenant, packet, revision]))
    try:
        offsets = range(0, len(rows), 40)
        for offset in offsets:
            engine.call("evidence-append", handle, *(frame(row) for row in rows[offset:offset+40]))
        digest, = engine.call("evidence-finish", handle)
    except BaseException:
        engine.call("evidence-abort", handle)
        raise
    return digest
