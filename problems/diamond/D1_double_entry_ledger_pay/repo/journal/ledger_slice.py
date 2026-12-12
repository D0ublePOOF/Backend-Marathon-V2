from ledger_projection import detail
import ledger_queries as query


def records(db, entries):
    return [detail(row, query.legs(db, row["ref"])) for row in entries]
