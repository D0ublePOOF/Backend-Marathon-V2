import re
from .read import events, read
from . import evidence, claim_refs
from .snapshot import collect
from .store import begin, maybe_read, seal
from ..errors import DomainError


READ_ACTIONS = {"clearance-view", "clearance-audit"}
WRITE_ACTIONS = {"clearance-draft", "clearance-seal"}
STATIONS = {"v1": "counter", "v2": "desktop", "v3": "office"}


def revision_of(body):
    value = body["revision"]
    if type(value) is not int or not 0 <= value <= 9007199254740991:
        raise DomainError("invalid_packet_revision", 422)
    return value


def draft(db, engine, tenant, packet, body, revision):
    wanted = revision_of(body)
    refs = claim_refs.references(body.get("recall_slips", []))
    existing = maybe_read(db, tenant, packet)
    if existing is not None:
        if existing["revision"] != wanted:
            raise DomainError("packet_conflict")
        return existing
    if wanted != revision:
        raise DomainError("stale_packet")
    digest, contents = collect(db, engine, tenant, packet, revision)
    filed = begin(db, tenant, packet, revision, digest, contents, STATIONS[body["wire_version"]])
    evidence.file(db, engine, tenant, packet, revision)
    if refs:
        claim_refs.remember(db, tenant, packet, refs)
    if "pool_slips" in body:
        claim_refs.register_pool(db, tenant, packet, body["pool_slips"])
    return filed


def finalize(db, tenant, packet, body, revision):
    stored = read(db, tenant, packet)
    supplied = body["digest"]
    if not isinstance(supplied, str) or not re.fullmatch(r"[a-f0-9]{64}", supplied):
        raise DomainError("invalid_packet_digest", 422)
    if supplied != stored["digest"] or revision_of(body) != stored["revision"]:
        raise DomainError("packet_conflict")
    if stored["state"] == "sealed":
        return stored
    if revision != stored["revision"]:
        raise DomainError("stale_packet")
    return seal(db, tenant, packet, revision, STATIONS[body["wire_version"]])


def dispatch(db, engine, action, body, revision):
    tenant, packet = body["tenant"], body["packet"]
    if action == "clearance-view":
        return read(db, tenant, packet)
    if action == "clearance-evidence":
        if body.get("attachment") == "fund":
            if "limit" in body or "after" in body:
                raise DomainError("pool_invalid", 422)
            record = read(db, tenant, packet)
            return {"packet":packet, "revision":record["revision"], "pages":claim_refs.current_pool_pages(db, tenant, packet)}
        if "attachment" in body:
            if body["attachment"] != "recall" or "limit" in body or "after" in body:
                raise DomainError("invalid_recall", 422)
            record = read(db, tenant, packet)
            pages = claim_refs.reprint(db, tenant, packet)
            return {"packet":packet, "revision":record["revision"], "pages":pages}
        return evidence.view(db, engine, tenant, packet, cursor=body.get("after"), limit=body.get("limit", 50))
    if action == "clearance-audit":
        return events(db, tenant, packet)
    if action == "clearance-draft":
        return draft(db, engine, tenant, packet, body, revision)
    return finalize(db, tenant, packet, body, revision)
