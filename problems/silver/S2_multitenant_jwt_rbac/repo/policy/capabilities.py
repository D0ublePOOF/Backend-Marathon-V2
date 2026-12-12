from assignments import assigned
from parcels import active_grants
from editions import expand_roles
from presentation import ordered


def effective(member, catalog):
    codes = expand_roles(assigned(member), catalog)
    codes.update(active_grants(member))
    codes.difference_update(member.get("withdrawn", []))
    return ordered(codes, catalog["display"])

def at_shift(member, catalog, shift):
    return effective({**member, "shift": max(member["shift"], shift)}, catalog)
