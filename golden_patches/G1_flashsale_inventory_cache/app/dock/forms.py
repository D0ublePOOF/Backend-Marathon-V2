import json

from app.errors import StockError
from app.fields import text, units


def read(kind, body):
    source = body.get("rows")
    if not isinstance(source, list) or not source:
        raise StockError(422, "The worksheet needs at least one line")
    normalized = []
    for item in source:
        if not isinstance(item, dict):
            raise StockError(422, "Invalid worksheet line")
        row = {"carton": text(item, "carton"), "first": units(item, "first"), "last": units(item, "last")}
        if row["last"] < row["first"]:
            raise StockError(422, "Reversed piece numbers")
        if kind == "manifest":
            row["shipment"] = text(item, "shipment")
        else:
            row["grade"] = text(item, "grade")
            choices = {"good", "scrap"} if kind == "release" else {"good", "hold", "scrap"}
            if row["grade"] not in choices:
                raise StockError(422, "Unknown disposition")
            if kind == "release":
                row["parent"] = text(item, "parent")
        normalized.append(row)
    return sorted(normalized, key=lambda row: (row["carton"], row["first"], row["last"], encode(row)))


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
