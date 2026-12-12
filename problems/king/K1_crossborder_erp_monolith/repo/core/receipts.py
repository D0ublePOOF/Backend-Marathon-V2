import json
from .errors import DomainError

def fingerprint(parts):
    return json.dumps(parts, ensure_ascii=False, separators=(",", ":"))

def lookup(db, tenant, kind, ref, signature):
    row = db.execute("SELECT signature,response FROM receipts WHERE tenant=? AND kind=? AND ref=?",
                     (tenant, kind, ref)).fetchone()
    if row is None:
        return None
    if row["signature"] != signature:
        raise DomainError("document_conflict")
    return json.loads(row["response"])

def remember(db, tenant, kind, ref, signature, response):
    db.execute("INSERT INTO receipts VALUES (?,?,?,?,?)",
               (tenant, kind, ref, signature, json.dumps(response, ensure_ascii=False)))

def scan_terms(body):
    if "offline" not in body:
        return None
    scan = body["offline"]
    if not isinstance(scan, dict) or set(scan) != {"device", "sequence"}:
        raise DomainError("invalid_scan", 422)
    device, sequence = scan["device"], scan["sequence"]
    if (not isinstance(device, str) or not device.strip() or len(device.encode("utf-8")) > 64
            or not isinstance(sequence, str) or not 1 <= len(sequence) <= 40
            or not sequence.isascii() or not sequence.isdecimal()):
        raise DomainError("invalid_scan", 422)
    return device, sequence.lstrip("0") or "0"


def offline_receipt(db, tenant, scan, ref, signature):
    row = db.execute("SELECT o.ref,o.signature,r.response FROM offline_refund o JOIN receipts r "
                     "ON r.tenant=o.tenant AND r.kind='refund' AND r.ref=o.ref "
                     "WHERE o.tenant=? AND o.device=? AND o.seq=?", (tenant, *scan)).fetchone()
    if row:
        if row["signature"] != signature:
            raise DomainError("scan_conflict")
        return json.loads(row["response"])
    if db.execute("SELECT 1 FROM returns WHERE tenant=? AND ref=?", (tenant, ref)).fetchone():
        raise DomainError("document_conflict")
    return None


def save_scan(db, tenant, scan, ref, signature):
    db.execute("INSERT INTO offline_refund VALUES(?,?,?,?,?)", (tenant, *scan, ref, signature))
