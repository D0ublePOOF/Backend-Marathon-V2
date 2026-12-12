from capabilities import at_shift, effective
from presentation import ordered


def compare(member, catalog, shift):
    current = set(effective(member, catalog))
    target = set(at_shift(member, catalog, shift))
    display = catalog["display"]
    return {
        "gained": ordered(target - current, display),
        "lost": ordered(current - target, display),
        "kept": ordered(current & target, display),
    }
