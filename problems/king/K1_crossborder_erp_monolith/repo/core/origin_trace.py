import json

from .errors import DomainError
from .origin_bounds import tight_range


MAX_NOTICES = 96
MAX_LINE = 1_000_000


def bad():
    raise DomainError("invalid_origin", 422)


def number(value, low, high):
    if type(value) is not int or not low <= value <= high:
        bad()
    return value


def label(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 80 or "\0" in value:
        bad()
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        bad()
    return value


def lot_id(value):
    if not isinstance(value, list) or len(value) != 2:
        bad()
    return [label(part) for part in value]


def shape(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        bad()


def quantity(row, *, loss=False):
    shape(row, ("units",) if loss else ("lot", "units"), ("marked",))
    units = number(row["units"], 0 if loss else 1, MAX_LINE)
    span = row.get("marked", [0, units])
    if not isinstance(span, list) or len(span) != 2:
        bad()
    lo = number(span[0], 0, units)
    hi = number(span[1], lo, units)
    result = {"units": units, "marked": [lo, hi]}
    if not loss:
        result["lot"] = lot_id(row["lot"])
    return result


def sides(rows, minimum):
    if not isinstance(rows, list) or not minimum <= len(rows) <= 8:
        bad()
    rows = sorted((quantity(row) for row in rows), key=lambda row: row["lot"])
    if len({tuple(row["lot"]) for row in rows}) != len(rows):
        bad()
    return rows


def normalize_event(event):
    if not isinstance(event, dict):
        bad()
    at = number(event.get("at"), 1, MAX_LINE)
    kind = event.get("kind")
    if kind == "receipt":
        shape(event, ("at", "kind", "output"))
        return {"at": at, "kind": kind, "output": quantity(event["output"])}
    if kind != "mix":
        bad()
    shape(event, ("at", "kind", "inputs", "outputs"), ("loss",))
    ins, outs = sides(event["inputs"], 1), sides(event["outputs"], 0)
    loss = quantity(event.get("loss", {"units": 0}), loss=True)
    if sum(r["units"] for r in ins) != sum(r["units"] for r in outs) + loss["units"]:
        bad()
    return {"at": at, "kind": kind, "inputs": ins, "outputs": outs, "loss": loss}


def pack(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def last_known(db, tenant, book):
    return db.execute("SELECT COALESCE(MAX(known),0) FROM origin_notices WHERE tenant=? AND book=?",
                      (tenant, book)).fetchone()[0]


def record(db, b):
    tenant, book, notice = b["tenant"], label(b.get("book")), label(b.get("notice"))
    prior = b.get("replaces")
    if prior is not None:
        prior = label(prior)
    if "event" not in b or (b["event"] is None and prior is None):
        bad()
    event = None if b["event"] is None else normalize_event(b["event"])
    payload = pack(event)
    prefix = (tenant, book)
    sql = "SELECT * FROM origin_notices WHERE tenant=? AND book=? AND notice=?"
    old = db.execute(sql, (*prefix, notice)).fetchone()
    if old:
        if old["replaces"] != prior or json.loads(old["event"]) != event:
            raise DomainError("origin_notice_conflict")
        return {k: old[k] for k in ("book", "notice", "root", "known", "replaces")}
    root = notice
    if prior is not None:
        previous = db.execute(sql, (*prefix, prior)).fetchone()
        if previous is None:
            raise DomainError("unknown_origin_notice", 404)
        root = previous["root"]
        head = db.execute("SELECT notice FROM origin_notices WHERE tenant=? AND book=? AND root=? "
                          "ORDER BY known DESC LIMIT 1", (*prefix, root)).fetchone()[0]
        if head != prior:
            raise DomainError("origin_replaced")
    known = last_known(db, tenant, book) + 1
    if known > MAX_NOTICES:
        raise DomainError("origin_book_full")
    db.execute("INSERT INTO origin_notices(tenant,book,known,notice,root,replaces,event) "
               "VALUES (?,?,?,?,?,?,?)", (*prefix, known, notice, root, prior, payload))
    return {"book": book, "notice": notice, "root": root, "known": known, "replaces": prior}


def visible(db, tenant, book, known, through):
    rows = db.execute("SELECT root,event FROM origin_notices WHERE tenant=? AND book=? AND known<=? "
                      "ORDER BY known", (tenant, book, known))
    heads = {root: json.loads(event) for root, event in rows}
    live = [(event["at"], root, event) for root, event in heads.items()
            if event is not None and event["at"] <= through]
    return [event for _, _, event in sorted(live)]


def selection(b):
    book = label(b.get("book"))
    through = number(b.get("through"), 0, MAX_LINE)
    allow = number(b.get("allow"), 0, 100_000_000)
    lots = b.get("lots")
    if not isinstance(lots, list) or not 1 <= len(lots) <= 16:
        bad()
    lots = sorted(lot_id(item) for item in lots)
    if len({tuple(item) for item in lots}) != len(lots):
        bad()
    return {"book": book, "through": through, "lots": lots, "allow": allow}


def evaluate(db, tenant, query, known):
    events = visible(db, tenant, query["book"], known, query["through"])
    units, minimum, maximum = tight_range(events, {tuple(lot) for lot in query["lots"]})
    allow = query["allow"]
    decision = "issue" if maximum <= allow else "deny" if minimum > allow else "hold"
    return {**query, "known": known, "units": units, "minimum": minimum,
            "maximum": maximum, "decision": decision}


def handle(db, action, b):
    tenant = b["tenant"]
    if action == "origin-record":
        return record(db, b)
    if action == "origin-range":
        query = selection(b)
        head = last_known(db, tenant, query["book"])
        known = number(b.get("known", head), 0, MAX_LINE)
        if known > head:
            raise DomainError("origin_ahead")
        return evaluate(db, tenant, query, known)
    packet, sheet = label(b.get("packet")), label(b.get("sheet"))
    key = (tenant, packet, sheet)
    old = db.execute("SELECT request,document FROM origin_certificates WHERE tenant=? AND packet=? AND sheet=?",
                     key).fetchone()
    if action == "origin-copy":
        if old is None:
            raise DomainError("unknown_origin_sheet", 404)
        return json.loads(old["document"])
    if action != "origin-file":
        raise DomainError("unknown_operation", 404)
    query = selection(b)
    if "known" in b:
        bad()
    if old:
        if json.loads(old["request"]) != query:
            raise DomainError("origin_sheet_conflict")
        return json.loads(old["document"])
    folder = db.execute("SELECT state,book_revision FROM clearance_packets WHERE tenant=? AND packet=?",
                        (tenant, packet)).fetchone()
    if folder is None:
        raise DomainError("unknown_packet", 404)
    if folder["state"] != "sealed":
        raise DomainError("unsealed_packet")
    cutoff = db.execute("SELECT known FROM origin_seal_cutoffs WHERE tenant=? AND packet=? AND book=?",
                        (tenant, packet, query["book"])).fetchone()
    known = cutoff[0] if cutoff else 0
    result = evaluate(db, tenant, query, known)
    if result["decision"] == "hold":
        raise DomainError("origin_not_proven")
    if result["decision"] == "deny":
        raise DomainError("origin_over_limit")
    document = {"packet": packet, "sheet": sheet, "revision": folder["book_revision"], **result}
    db.execute("INSERT INTO origin_certificates(tenant,packet,sheet,request,document) VALUES (?,?,?,?,?)",
               (*key, pack(query), pack(document)))
    return document
