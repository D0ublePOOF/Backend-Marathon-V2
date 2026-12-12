from collections import defaultdict
from itertools import groupby
from operator import itemgetter

from errors import Rejected
from sql_loader import queries

Q = queries("closing")


def movements(db):
    net = defaultdict(int)
    vouchers = db.execute(Q["legs"])
    for _, entries in groupby(vouchers, key=itemgetter("ref")):
        running = 0
        for entry in entries:
            delta = entry["delta"]
            net[entry["account"]] += delta
            running += delta
        if running != 0:
            raise Rejected("INVARIANT")
    return net


def snapshot(db):
    net = movements(db)
    total = 0
    lines = []
    for row in db.execute(Q["origin"]):
        account = row["account"]
        opening = row["opening"]
        delta = net.pop(account, 0)
        reconstructed = opening + delta
        if row["balance"] != reconstructed:
            raise Rejected("INVARIANT")
        total += reconstructed
        lines.append((account, str(opening), str(delta), str(reconstructed)))
    if net:
        raise Rejected("INVARIANT")
    counts = db.execute(Q["counts"]).fetchone()
    fees = next(balance for account, _, _, balance in lines if account == "@fees")
    return (str(total), fees, counts["posted"], counts["reversed"]), lines
