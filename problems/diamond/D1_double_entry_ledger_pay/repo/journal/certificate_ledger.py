from certificate_data import source_legs, source_vouchers
from ledger_projection import detail


def vouchers(db, revision):
    legs = source_legs(db, revision)
    return [detail(row, legs[row["ref"]]) for row in source_vouchers(db, revision)]
