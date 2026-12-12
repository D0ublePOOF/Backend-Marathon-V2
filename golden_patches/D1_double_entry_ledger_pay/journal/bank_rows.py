from amounts import cents
from errors import Rejected


def rows_from(command):
    raw_rows = command.get("rows")
    if not isinstance(raw_rows, list) or len(raw_rows) > 256:
        raise Rejected("INVALID")
    distinct = {}
    for row in raw_rows:
        if not isinstance(row, dict):
            raise Rejected("INVALID")
        account = row.get("account")
        if not isinstance(account, str) or not account or len(account) > 160:
            raise Rejected("INVALID")
        amount = cents(row.get("balance"))
        if account in distinct:
            raise Rejected("INVALID")
        distinct[account] = amount
    return list(distinct.items())
