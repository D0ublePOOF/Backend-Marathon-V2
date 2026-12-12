"""Consolidate the individual reserve sheets sent to the head office."""
from . import claim_exposure, desk_register
from .errors import DomainError
from .origin_trace import label, number, shape


def validate(members, cut):
    if not isinstance(members, list) or not 1 <= len(members) <= 6:
        raise DomainError("pool_invalid", 422)
    try:
        shape(cut, ("origin", "cost", "bank"))
        for value in cut.values():
            number(value, 0, 2**53 - 1)
        claims = set()
        for member in members:
            shape(member, ("claim", "version", "weight"))
            claims.add(label(member["claim"]))
            number(member["version"], 0, 2**53 - 1)
            number(member["weight"], 1, 1_000_000)
    except DomainError as error:
        raise DomainError("pool_invalid", 422) from error
    if len(claims) != len(members):
        raise DomainError("pool_invalid", 422)


def assert_current(db, tenant, members, cut):
    validate(members, cut)
    first = members[0]
    row = desk_register.fetch(db, tenant, first["claim"])
    if row["version"] != first["version"] or claim_exposure.current_cut(db, tenant, row) != cut:
        raise DomainError("pool_stale")


def quote(db, engine, tenant, members, cut):
    validate(members, cut)
    schedules = {"lower": [], "upper": []}
    for member in members:
        claim = member["claim"]
        sheet = desk_register.fetch(db, tenant, claim, member["version"])
        estimate = claim_exposure.quote(db, engine, tenant, claim, sheet, cut)
        for side, lines in schedules.items():
            for row in estimate[side]:
                lines.append({"claim": claim, **row})
    for lines in schedules.values():
        lines.sort(key=lambda row: (row["claim"], row["line"]))
    low = sum(int(row["net"]) for row in schedules["lower"])
    high = sum(int(row["net"]) for row in schedules["upper"])
    return {"cut": cut, "low": str(low), "high": str(high), **schedules}
