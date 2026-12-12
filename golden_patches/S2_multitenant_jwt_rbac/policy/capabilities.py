from domain_roles import local_catalog
from assignments import assigned
from parcels import active_grants
from editions import expand_roles
from presentation import ordered
from revocations import apply
from catalog_actions import display


def effective(member, catalog):
    catalog = local_catalog(catalog)
    codes = expand_roles(assigned(member), catalog)
    codes.update(active_grants(member))
    codes = apply(codes, member)
    return ordered(codes, display(catalog))

def at_shift(member, catalog, shift):
    return effective({**member, "shift": shift}, catalog)
