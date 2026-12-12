from collections import Counter

from certificate_data import check_origin
from errors import Rejected


def _posted_entries(db, document):
    balances = Counter()
    entries = {}
    reversals = set()
    last = 0
    counts = Counter()
    for entry in document["entries"]:
        revision = int(entry["revision"])
        if not last < revision <= int(document["revision"]):
            raise Rejected("RECONCILE")
        last = revision
        ref = entry["ref"]
        if ref in entries:
            raise Rejected("RECONCILE")
        legs = {leg["account"]: int(leg["delta"]) for leg in entry["legs"]}
        if len(legs) != len(entry["legs"]) or sum(legs.values()) != 0:
            raise Rejected("RECONCILE")
        kind = entry["kind"]
        if kind == "P":
            amount = int(entry["amount"])
            fee = int(entry["fee"])
            expected = {entry["from"]: -amount - fee, entry["to"]: amount, "@fees": fee}
            if entry["origin"] is not None or legs != expected:
                raise Rejected("RECONCILE")
        elif kind == "R":
            origin = entry["origin"]
            if origin in reversals or origin not in entries or origin != check_origin(db, ref):
                raise Rejected("RECONCILE")
            if legs != {name: -amount for name, amount in entries[origin].items()}:
                raise Rejected("RECONCILE")
            reversals.add(origin)
        else:
            raise Rejected("RECONCILE")
        entries[ref] = legs
        counts[kind] += 1
        balances.update(legs)
    if counts["P"] != document["posted"] or counts["R"] != document["reversed"]:
        raise Rejected("RECONCILE")
    return balances


def check_document(db, document):
    balances = _posted_entries(db, document)
    known = set()
    total = 0
    fees = None
    for line in document["accounts"]:
        account = line["account"]
        if account in known:
            raise Rejected("RECONCILE")
        known.add(account)
        opening, movement, current = (int(line[key]) for key in ("opening", "movement", "balance"))
        if current < 0 or opening + movement != current or balances[account] != movement:
            raise Rejected("RECONCILE")
        total += current
        if account == "@fees":
            fees = current
    if balances.keys() - known or fees is None or total != int(document["total"]) or fees != int(document["fees"]):
        raise Rejected("RECONCILE")
