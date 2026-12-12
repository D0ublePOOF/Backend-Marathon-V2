"""Physical shipments and the insured lines with an interest in each shipment."""
from collections import defaultdict

from .errors import DomainError


def common_form(forms):
    first = forms[0]
    for form in forms[1:]:
        if any(form[key] != first[key] for key in ("book", "statement", "through")):
            raise DomainError("pool_mismatch")
    return first


def assemble(members, forms):
    by_lot = {}
    holders = defaultdict(list)
    policies = []
    for member, form in zip(members, forms):
        claim = member["claim"]
        for line in form["lines"]:
            lot = tuple(line["lot"])
            previous = by_lot.setdefault(lot, line)
            if any(line[key] != previous[key] for key in ("ticket", "offset", "units")):
                raise DomainError("pool_mismatch")
            holders[lot].append(((claim, line["line"]), member["weight"]))
        for cover in form["covers"]:
            policies.append((cover["voucher"], [(claim, name) for name in cover["lines"]]))

    lot_keys = sorted(by_lot)
    lots = [by_lot[key] for key in lot_keys]
    if len(lots) > 6 or sum(line["units"] for line in lots) > 12:
        raise DomainError("pool_mismatch")
    blocks = sorted((line["ticket"], line["offset"], line["units"]) for line in lots)
    for (ticket, offset, count), (other, first, _) in zip(blocks, blocks[1:]):
        if ticket == other and offset + count > first:
            raise DomainError("pool_mismatch")
    return lots, [holders[key] for key in lot_keys], policies
