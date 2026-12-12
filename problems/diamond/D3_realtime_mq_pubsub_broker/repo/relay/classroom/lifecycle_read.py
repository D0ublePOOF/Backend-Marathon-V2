from .params import scope, statements


def lifecycle(db, command):
    params = {**scope(command), "after": command["after"], "key": command["key"], "count": command["count"] + 1}
    results = db.execute(statements["page_lifecycle"], params).fetchall()
    rows = [dict(row) for row in results[:command["count"]]]
    return {"rows": rows, "next": rows[-1]["event"] if len(results) > command["count"] else None}
