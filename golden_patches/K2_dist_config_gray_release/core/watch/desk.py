import json

from .. import plans
from ..errors import DomainError
from . import archive, wall
from .input import integer, name, read_packet
from .seats import arrange, conflict
from .relief import relief
from .passage import passage


def selected_visits(engine, plan, visits):
    selected = []
    for row in visits:
        if row["lane"] != "all":
            branch = "stable"
            if plan["candidate"] is not None:
                _, branch = engine.call("bucket", plan["salt"].encode().hex(),
                                        row["subject"].encode().hex(), plan["weight"])
            if row["lane"] != branch:
                continue
        selected.append(row)
    return selected


def prepare(db, engine, tenant, packet):
    plan = plans.at(db, tenant, packet["generation"])
    selected = selected_visits(engine, plan, packet["visits"])
    capacity = wall.capacities(db, tenant, packet["rooms"], packet["cut"])
    assignment = arrange(selected, capacity)
    blocked = conflict(selected, capacity) if assignment is None else []
    assigned, free = assignment if assignment is not None else ([], capacity)
    return dict(generation=packet["generation"], cut=packet["cut"], assigned=assigned,
                free=free, blocked=blocked), selected, capacity


def transfer(db, tenant, book, body):
    key = name(body.get("request"))
    expected = integer(body.get("expect"), 0, 2**53 - 1)
    rows = body.get("moves")
    if not isinstance(rows, list) or not rows:
        raise DomainError("watch_moves")
    moves = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("ticket"), str) or not isinstance(row.get("room"), str):
            raise DomainError("watch_moves")
        if row["ticket"] in moves:
            raise DomainError("watch_moves")
        moves[row["ticket"]] = row["room"]
    prior = archive.exchange_receipt(db, tenant, book, key)
    if prior:
        if archive.encode(moves) != prior["moves"]:
            raise DomainError("watch_conflict")
        return json.loads(prior["sheet"])
    current = archive.edition(db, tenant, book)
    if current["edition"] != expected:
        raise DomainError("watch_stale")
    assignments = {r["ticket"]: r["room"] for r in current["assigned"]}
    if not moves.keys() <= assignments.keys():
        raise DomainError("watch_moves")
    source = archive.original(db, tenant, book)
    result = arrange(json.loads(source["selected"]), json.loads(source["capacity"]), {**assignments, **moves})
    if result is None:
        raise DomainError("watch_moves")
    assigned, free = result
    sheet = dict(current, edition=expected + 1, assigned=assigned, free=free)
    archive.record(db, tenant, sheet)
    db.execute("INSERT INTO watch_exchange VALUES(?,?,?,?,?)",
               (tenant, book, key, archive.encode(moves), archive.encode(sheet)))
    return sheet


def handle(db, engine, tenant, head, action, body):
    if action == "watchNotice":
        return wall.notice(db, tenant, body)
    book = name(body.get("book")) if action != "watchPreview" else None
    if action == "watchPrint":
        number = integer(body["edition"], 1, 2**53 - 1) if "edition" in body else None
        return archive.edition(db, tenant, book, number)
    if action == "watchPassage":
        return passage(db, tenant, book, body)
    if action == "watchRelief":
        return relief(db, tenant, book, body)
    if action == "watchTransfer":
        return transfer(db, tenant, book, body)
    packet = read_packet(body.get("packet"))
    if action == "watchSeal":
        source = archive.original(db, tenant, book)
        if source:
            if source["packet"] != archive.encode(packet):
                raise DomainError("watch_conflict")
            return archive.edition(db, tenant, book, 1)
    sheet, selected, capacity = prepare(db, engine, tenant, packet)
    if action == "watchPreview":
        return sheet
    if sheet["blocked"]:
        raise DomainError("watch_blocked")
    sheet.update(book=book, edition=1)
    archive.remember(db, tenant, book, packet, selected, capacity)
    archive.record(db, tenant, sheet)
    return sheet
