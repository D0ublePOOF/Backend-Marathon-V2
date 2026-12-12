from .queries import run
from .stock import save


def save_closeout(db, tenant, key, before, revision, document, station, rows):
    variance = str(sum(int(row.variance) for row in rows))
    run(db, "start", tenant, key, before, revision, document, variance, station)
    for line, entry in enumerate(rows, 1):
        run(db, "save_settlement", tenant, entry.reference, entry.destination, entry.rate, entry.variance, revision)
        run(db, "insert_slip", tenant, key, line, entry.reference, entry.destination,
            entry.rate, entry.variance, entry.units)
        for transfer in entry.transfers:
            save(db, tenant, entry.reference, transfer)
            run(db, "insert_move", tenant, key, line, transfer.source, transfer.destination, transfer.units)
