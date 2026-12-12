import base64
import json

from ..errors import DomainError


def engine_data(tenant, packet, revision, stock):
    envelope = [tenant, packet, revision, sorted(stock.items())]
    canonical = json.dumps(envelope, ensure_ascii=False, separators=(",", ":"))
    return base64.b64encode(canonical.encode("utf-8")).decode("ascii")


def collect(db, engine, tenant, packet, revision):
    postings = [row[0] for row in db.execute("SELECT amount FROM postings WHERE tenant=? ORDER BY id", (tenant,))]
    bins = dict(db.execute("SELECT warehouse,on_hand FROM bins WHERE tenant=? ORDER BY warehouse", (tenant,)))
    # The document includes ordered postings. Partitioning only bounds the frame size.
    handle, = engine.call("packet-open", engine_data(tenant, packet, revision, bins))
    try:
        for offset in range(0, len(postings), 100):
            engine.call("packet-append", handle, *postings[offset:offset + 100])
        reply = engine.call("packet-finish", handle)
    except BaseException:
        engine.call("packet-abort", handle)
        raise
    if len(reply) != 2:
        raise DomainError("clearing_reply_invalid", 503)
    net, digest = reply
    return digest, {"net": net, "stock": bins, "posting_count": len(postings)}
