import json


def command(db, tenant, op, body):
    book = body.get("book", "")
    if op == "trust_open":
        terms = body.get("lines", [])
        db.execute("INSERT OR REPLACE INTO trust_book VALUES(?,?,?)", (tenant, book, json.dumps(terms)))
        return 201, {"book": book, "lines": terms}
    if op in {"trust_view", "trust_bridge"}:
        return 200, {"book": book, "lines": []}
    return 404, {"error": "trust_ticket"}
