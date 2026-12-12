from core.errors import DomainError
from .sql import query


def report(db, tenant, request):
    count, after = request.get("count", 12), request.get("after")
    if type(count) is not int or not 1 <= count <= 24:
        raise DomainError("invalid_page", 422)
    if after is not None and not isinstance(after, str):
        raise DomainError("invalid_page", 422)
    all_rows = query(db, "manifest_page", tenant=tenant, after=after, count=count + 1).fetchall()
    rows = [dict(row) for row in all_rows[:count]]
    return {"rows": rows, "next": rows[-1]["ticket"] if len(all_rows) > count else None}
