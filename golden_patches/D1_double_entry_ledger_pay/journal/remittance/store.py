import json
from errors import Rejected


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def load_document(db, kind, ticket, required=True):
    row = db.execute(
        "SELECT body FROM remit_desk WHERE kind=? AND ticket=?", (kind, ticket)
    ).fetchone()
    if row is not None:
        return json.loads(row["body"])
    if required:
        raise Rejected("MISSING")
    return None


def deposit(db, kind, ticket, value):
    before = load_document(db, kind, ticket, required=False)
    if before is None:
        db.execute("INSERT INTO remit_desk(kind,ticket,body) VALUES(?,?,?)",
                   (kind, ticket, encoded(value)))
    elif before != value:
        raise Rejected("CONFLICT")
    return value


def load_roll(db, ticket, required=True):
    row = db.execute("SELECT * FROM remit_roll WHERE ticket=?", (ticket,)).fetchone()
    if row is None:
        if required:
            raise Rejected("MISSING")
        return None
    return {name: json.loads(row[name]) for name in ("identity", "summary", "history", "movements")}


def save_roll(db, request, summary, history, movements):
    db.execute(
        "INSERT INTO remit_roll(ticket,parent,identity,summary,history,movements) "
        "VALUES(?,?,?,?,?,?)",
        (request["roll"], request["parent"], encoded(request), encoded(summary),
         encoded(history), encoded(movements))
    )


def reaches(db, ancestor, descendant):
    # A roll can only name a parent which has already been filed.
    current = descendant
    while current is not None:
        if current == ancestor:
            return True
        row = db.execute("SELECT parent FROM remit_roll WHERE ticket=?", (current,)).fetchone()
        if row is None:
            raise Rejected("MISSING")
        current = row["parent"]
    return False
