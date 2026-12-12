from ..errors import DomainError
from . import wall


def handle(db, engine, tenant, head, action, body):
    if action == "watchNotice":
        return wall.notice(db, tenant, body)
    packet = body.get("packet", {})
    capacity = {item["room"]: item["slots"] for item in packet.get("rooms", [])}
    sheet = {"generation": head["generation"], "cut": 0, "assigned": [],
             "free": capacity, "blocked": []}
    if action == "watchPreview":
        return sheet
    if action == "watchSeal":
        return dict(sheet, book=body["book"], edition=1)
    raise DomainError("watch_book", 404)
